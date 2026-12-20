#!/usr/bin/env python3
"""대천해수욕장 현재 날씨(기상청 초단기실황)·미세먼지(에어코리아)를 받아 data/weather.json 으로 저장.
인증키는 환경변수 DATA_GO_KR_KEY (GitHub Secrets). 출처표시: 기상청, 한국환경공단."""
import os, json, math, time, urllib.request, urllib.parse, datetime, sys
KEY = os.environ.get("DATA_GO_KR_KEY", "").strip()
if not KEY: sys.exit("DATA_GO_KR_KEY 없음")
KST = datetime.timezone(datetime.timedelta(hours=9))
now = datetime.datetime.now(KST)

def grid(lat, lon):  # 기상청 격자 변환(LCC)
    RE, GRID, SLAT1, SLAT2, OLON, OLAT, XO, YO = 6371.00877, 5.0, 30.0, 60.0, 126.0, 38.0, 43, 136
    D = math.pi / 180; re = RE / GRID
    s1, s2, olon, olat = SLAT1 * D, SLAT2 * D, OLON * D, OLAT * D
    sn = math.log(math.cos(s1) / math.cos(s2)) / math.log(math.tan(math.pi / 4 + s2 / 2) / math.tan(math.pi / 4 + s1 / 2))
    sf = math.tan(math.pi / 4 + s1 / 2) ** sn * math.cos(s1) / sn
    ro = re * sf / math.tan(math.pi / 4 + olat / 2) ** sn
    ra = re * sf / math.tan(math.pi / 4 + lat * D / 2) ** sn
    th = lon * D - olon
    th = th - 2 * math.pi if th > math.pi else th + 2 * math.pi if th < -math.pi else th
    return int(ra * math.sin(th * sn) + XO + 0.5), int(ro - ra * math.cos(th * sn) + YO + 0.5)

def get(url, params, tries=3):
    q = urllib.parse.urlencode({**params, "serviceKey": KEY}, safe="%")  # 인코딩된 키도 그대로 통과
    if "%" not in KEY: q = urllib.parse.urlencode({**params, "serviceKey": KEY})
    for n in range(tries):  # 공공 API가 가끔 응답 시간 초과 → 몇 번 다시 시도
        try:
            with urllib.request.urlopen(url + "?" + q, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if n == tries - 1: raise
            print(f"재시도 {n + 1}/{tries - 1}:", e, file=sys.stderr)
            time.sleep(10 * (n + 1))

try:  # 한쪽만 실패하면 그쪽 값은 직전 파일 것을 그대로 씀
    prev = json.load(open("data/weather.json", encoding="utf-8"))
except Exception:
    prev = {}
KMA_KEYS = ("temp", "humidity", "wind", "windDir", "rain1h", "pty", "obsTime")
AIR_KEYS = ("pm10", "pm25", "airStation")

out = {"updated": now.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "place": "대천해수욕장"}
try:
    nx, ny = grid(36.316, 126.512)
    base = now - datetime.timedelta(minutes=45)  # 매시 40분 이후 제공
    j = get("https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtNcst",
            {"pageNo": 1, "numOfRows": 100, "dataType": "JSON", "base_date": base.strftime("%Y%m%d"), "base_time": base.strftime("%H00"), "nx": nx, "ny": ny})
    v = {i["category"]: i["obsrValue"] for i in j["response"]["body"]["items"]["item"]}
    out.update(temp=float(v["T1H"]), humidity=float(v["REH"]), wind=float(v["WSD"]), windDir=float(v["VEC"]), rain1h=v.get("RN1"), pty=int(float(v.get("PTY", 0))), obsTime=base.strftime("%H:00"))
except Exception as e:
    print("기상청 실패:", e, file=sys.stderr)
try:
    j = get("https://apis.data.go.kr/B552584/ArpltnInforInqireSvc/getCtprvnRltmMesureDnsty",
            {"returnType": "json", "numOfRows": 200, "pageNo": 1, "sidoName": "충남", "ver": "1.0"})
    items = j["response"]["body"]["items"]
    pick = next((i for n in ("대천2동", "대천동", "보령") for i in items if n in i.get("stationName", "")), None) \
        or next((i for i in items if "보령" in (i.get("addr") or "")), None)
    if pick:
        f = lambda x: int(x) if str(x).isdigit() else None
        out.update(pm10=f(pick.get("pm10Value")), pm25=f(pick.get("pm25Value")), airStation=pick.get("stationName"))
    else:
        print("보령 측정소 못 찾음:", [i.get("stationName") for i in items][:40], file=sys.stderr)
except Exception as e:
    print("에어코리아 실패:", e, file=sys.stderr)
if "temp" not in out and "pm10" not in out:
    # 두 곳 모두 실패: 작업을 실패로 끝내지 않고 기존 파일을 그대로 둔다(다음 실행에서 다시 받음)
    print("::warning::기상청·에어코리아 모두 응답 없음 — 기존 날씨 유지")
    sys.exit(0)
for keys, name in ((KMA_KEYS, "temp"), (AIR_KEYS, "pm10")):
    if name not in out:
        out.update({k: prev[k] for k in keys if k in prev})
json.dump(out, open("data/weather.json", "w", encoding="utf-8"), ensure_ascii=False)
print(out)
