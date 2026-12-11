"""커리어넷 학과정보 Open API에서 사이트의 추천 학과 자료를 받아 majors.json으로 저장합니다.

인증키는 저장소 Settings > Secrets and variables > Actions의 CAREERNET_KEY에 넣고,
Actions 탭의 'careernet' 워크플로를 실행하면 이 스크립트가 돌아갑니다.
키는 파일이나 화면에 남지 않습니다.
"""
import json, os, re, sys, datetime, urllib.parse, urllib.request

KEY = os.environ.get("CAREERNET_KEY", "").strip()
BASE = "https://www.career.go.kr/cnet/openapi/getOpenApi"

# 사이트 학과명 -> 커리어넷에서 찾을 검색어(앞에서부터 시도)
MAP = {
    "AI소프트웨어학과": ["인공지능", "소프트웨어"],
    "컴퓨터공학부": ["컴퓨터공학"],
    "IT경영학과": ["경영정보", "IT경영"],
    "디스플레이반도체공학과": ["반도체", "디스플레이"],
    "전자공학과": ["전자공학"],
    "미래자동차공학부": ["자동차공학", "자동차"],
    "건축학부": ["건축학", "건축공학"],
    "소방방재안전학과": ["소방", "방재"],
    "산업경영공학과": ["산업공학", "산업경영"],
    "간호학과": ["간호"],
    "물리치료학과": ["물리치료"],
    "응급구조학과": ["응급구조"],
    "미디어커뮤니케이션학부": ["신문방송", "미디어커뮤니케이션", "광고홍보"],
    "영화영상학과": ["영화", "영상"],
    "디자인학부": ["시각디자인", "디자인"],
    "상담심리학과": ["심리"],
    "사회복지학과": ["사회복지"],
    "경찰행정법학과": ["경찰행정"],
    "경영학과": ["경영학"],
    "관광호텔경영학과": ["호텔", "관광"],
    "항공서비스학과": ["항공서비스", "항공"],
    "스포츠과학과": ["체육", "스포츠"],
    "피트니스재활학과": ["재활", "운동"],
    "무도경호학과": ["경호"],
}


def call(**params):
    params.update(apiKey=KEY, svcType="api", contentType="json")
    url = BASE + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "haedal-ipsi-mate"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def items(data):
    c = (data or {}).get("dataSearch", {}).get("content", [])
    return c if isinstance(c, list) else [c]


def clean(t):
    t = re.sub(r"<[^>]+>", " ", str(t or ""))
    t = t.replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    return re.sub(r"\s+", " ", t).strip()


def short(t, n=320):
    t = clean(t)
    if len(t) <= n:
        return t
    cut = t[:n]
    end = max(cut.rfind("다."), cut.rfind(". "))
    return cut[: end + 2].strip() if end > 80 else cut.rstrip() + "…"


def detail(seq):
    c = items(call(svcCode="MAJOR_VIEW", gubun="univ_list", majorSeq=seq))
    if not c:
        return None
    c = c[0]
    enter = []
    ef = c.get("enter_field") or []
    if isinstance(ef, dict):
        ef = ef.get("content", [ef])
    if isinstance(ef, dict):
        ef = [ef]
    for e in ef:
        if isinstance(e, dict):
            g, d = clean(e.get("gradeuate")), short(e.get("description"), 160)
            if g and d:
                enter.append([g, d])
    return {
        "summary": short(c.get("summary")),
        "job": clean(c.get("job")),
        "qual": clean(c.get("qualifications")),
        "enter": enter[:5],
    }


def main():
    if not KEY:
        sys.exit("CAREERNET_KEY가 비어 있습니다. 저장소 Secrets에 인증키를 넣어 주세요.")
    out, miss = {}, []
    for dept, kws in MAP.items():
        got = None
        for kw in kws:
            try:
                lst = items(call(svcCode="MAJOR", gubun="univ_list", searchTitle=kw, perPage=20))
            except Exception as e:  # 네트워크·키 오류
                print(f"[{dept}] 목록 조회 실패: {e}")
                continue
            pick = next((x for x in lst if isinstance(x, dict) and kw in (x.get("mClass") or "")), None) or \
                   next((x for x in lst if isinstance(x, dict) and x.get("majorSeq")), None)
            if not pick:
                continue
            try:
                d = detail(pick["majorSeq"])
            except Exception as e:
                print(f"[{dept}] 상세 조회 실패: {e}")
                continue
            if d and d["summary"]:
                d["cn"] = clean(pick.get("mClass") or pick.get("facilName") or kw)
                got = d
                break
        if got:
            out[dept] = got
            print(f"[{dept}] <- 커리어넷 '{got['cn']}'")
        else:
            miss.append(dept)
            print(f"[{dept}] 자료를 찾지 못해 사이트 기본 설명을 씁니다.")
    if not out:
        sys.exit("받은 자료가 없습니다. 인증키 승인 여부와 응답 메시지를 확인해 주세요.")
    doc = {
        "source": "커리어넷 학과정보 (한국직업능력개발원)",
        "fetched": datetime.date.today().isoformat(),
        "majors": out,
    }
    with open("majors.json", "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(f"저장: {len(out)}개 학과, 못 찾은 학과 {len(miss)}개 {miss}")


if __name__ == "__main__":
    main()
