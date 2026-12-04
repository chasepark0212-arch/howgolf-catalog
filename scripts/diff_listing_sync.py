#!/usr/bin/env python3
"""
해외 골프상품(howgolf.co.kr) 증분 수집용 목록 비교(Diff) 스크립트.

사용법:
  python scripts/diff_listing_sync.py --listing <신규_목록_스캔.json> [--current data/products.json] [--image-master data/image_master.json] [--out sync_plan.json]
  python scripts/diff_listing_sync.py --self-test

입력 목록 JSON 형식 (배열):
[
  {
    "product_id": "50291",
    "category": "항공패키지",
    "sub_region": "일본",
    "title": "[진에어] 미야코지마 3색골프 브리즈베이 마리나 3박4일 항공패키지",
    "price_min": 1490000,
    "price_raw": "1,490,000원~",
    "thumbnail_url": "https://media.eoding.com/...",
    "detail_url": "https://www.howgolf.co.kr/master/50291"
  }
]

출력(sync_plan.json):
- summary: 전체/신규/종료/변동/미변동/제외/신규리샷필요/잠금보호 건수 요약
- excluded_by_rules: 국내골프·단독호텔·단독항공 등 제외 규칙에 걸린 항목
- need_detail_fetch: 상세페이지 진입이 필요한 항목 (new + price_or_title_changed)
- need_reshoot_urls: image_master.json에 아직 없는 신규 이미지 URL path 목록 (APPROVED_LOCKED 및 기존 완료본 100% 재사용)
- removed: 기존 카탈로그에 있었으나 신규 목록에서 사라진 상품 목록
- unchanged_product_ids: 상세 재방문·이미지 재촬영·소개문구 재생성 없이 100% 재사용할 상품 ID 목록
"""

import argparse
import json
import os
import re
import urllib.parse

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CURRENT = os.path.join(BASE_DIR, "data", "products.json")
DEFAULT_IMAGE_MASTER = os.path.join(BASE_DIR, "data", "image_master.json")

FORBIDDEN_PATTERNS = [
    ("DOMESTIC_GOLF", re.compile(r"국내\s*골프|제주\s*1박\s*2일|강원\s*1박\s*2일", re.I)),
    ("HOTEL_ONLY", re.compile(r"호텔\s*단독|숙박\s*단독", re.I)),
    ("FLIGHT_ONLY", re.compile(r"항공권\s*단독|단독\s*발권", re.I)),
]


def url_path_key(url):
    if not url:
        return ""
    s = str(url).strip()
    if s.startswith("./"):
        return s
    try:
        return urllib.parse.urlsplit(s).path
    except Exception:
        return s


def load_image_master(path):
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("images", data) if isinstance(data, dict) else {}
    except Exception:
        return {}


def check_forbidden(item):
    reasons = []
    title = str(item.get("title") or "")
    category = str(item.get("category") or "")
    if "국내" in category:
        reasons.append("DOMESTIC_CATEGORY")
    for code, pat in FORBIDDEN_PATTERNS:
        if pat.search(title):
            reasons.append(code)
    return reasons


def compute_diff(current_items, scanned_items, image_master=None):
    image_master = image_master or {}
    curr_by_id = {str(x["product_id"]): x for x in current_items}
    seen_scanned = {}
    excluded_by_rules = []

    for raw in scanned_items:
        pid = str(raw.get("product_id") or "").strip()
        if not pid:
            continue
        item = dict(raw)
        item["product_id"] = pid
        reasons = check_forbidden(item)
        if reasons:
            excluded_by_rules.append({
                "product_id": pid,
                "title": item.get("title"),
                "category": item.get("category"),
                "reasons": reasons,
            })
            continue
        seen_scanned[pid] = item

    new_items = []
    changed_items = []
    unchanged_ids = []
    need_reshoot_map = {}
    locked_protected = 0

    def queue_image_if_needed(raw_url, pid, title, role):
        nonlocal locked_protected
        p_key = url_path_key(raw_url)
        if not p_key or p_key.startswith("./assets/"):
            return
        rec = image_master.get(p_key)
        if rec:
            if rec.get("status") in ("APPROVED_LOCKED", "OFFICIAL_REPLACED"):
                locked_protected += 1
                return
            if rec.get("local_url") and str(rec.get("local_url")).endswith(".webp"):
                return
        if p_key not in need_reshoot_map:
            need_reshoot_map[p_key] = {
                "url_path": p_key,
                "source_url": raw_url,
                "role": role,
                "product_ids": [pid],
                "sample_title": title,
            }
        elif pid not in need_reshoot_map[p_key]["product_ids"]:
            need_reshoot_map[p_key]["product_ids"].append(pid)

    for pid, sc in seen_scanned.items():
        if pid not in curr_by_id:
            new_items.append(sc)
            queue_image_if_needed(sc.get("thumbnail_url"), pid, sc.get("title", ""), "thumbnail")
            continue

        cur = curr_by_id[pid]
        changes = []

        if (sc.get("title") or "").strip() != (cur.get("title") or "").strip():
            changes.append(f"title: {cur.get('title')!r} -> {sc.get('title')!r}")

        if sc.get("price_min") != cur.get("price_min"):
            changes.append(f"price_min: {cur.get('price_min')} -> {sc.get('price_min')}")

        if (sc.get("category") or "") != (cur.get("category") or ""):
            changes.append(f"category: {cur.get('category')} -> {sc.get('category')}")

        cur_orig_path = url_path_key(cur.get("original_thumbnail_url") or cur.get("thumbnail_url"))
        sc_thumb_path = url_path_key(sc.get("thumbnail_url"))
        cur_master = image_master.get(cur_orig_path) or {}
        if cur_master.get("status") in ("APPROVED_LOCKED", "OFFICIAL_REPLACED"):
            locked_protected += 1
        elif sc_thumb_path and cur_orig_path and sc_thumb_path != cur_orig_path:
            changes.append("thumbnail_url_changed")
            queue_image_if_needed(sc.get("thumbnail_url"), pid, sc.get("title", ""), "thumbnail")
        elif not str(cur.get("thumbnail_url") or "").endswith(".webp"):
            queue_image_if_needed(cur.get("original_thumbnail_url") or cur.get("thumbnail_url"), pid, cur.get("title", ""), "thumbnail")

        if changes:
            changed_items.append({
                "product_id": pid,
                "title": sc.get("title"),
                "detail_url": sc.get("detail_url") or cur.get("detail_url"),
                "changes": changes,
                "scanned": sc,
            })
        else:
            unchanged_ids.append(pid)

    removed_items = []
    for pid, cur in curr_by_id.items():
        if pid not in seen_scanned:
            removed_items.append({
                "product_id": pid,
                "category": cur.get("category"),
                "sub_region": cur.get("sub_region"),
                "title": cur.get("title"),
                "detail_url": cur.get("detail_url"),
            })

    need_detail_fetch = [
        {"product_id": x["product_id"], "action": "NEW", "title": x.get("title"), "detail_url": x.get("detail_url")}
        for x in new_items
    ] + [
        {"product_id": x["product_id"], "action": "UPDATE", "title": x.get("title"), "detail_url": x.get("detail_url"), "changes": x["changes"]}
        for x in changed_items
    ]

    need_reshoot_urls = list(need_reshoot_map.values())

    return {
        "summary": {
            "current_count": len(current_items),
            "scanned_raw_count": len(scanned_items),
            "excluded_by_rules_count": len(excluded_by_rules),
            "new_count": len(new_items),
            "changed_count": len(changed_items),
            "removed_count": len(removed_items),
            "unchanged_reused_count": len(unchanged_ids),
            "need_detail_fetch_count": len(need_detail_fetch),
            "need_reshoot_urls_count": len(need_reshoot_urls),
            "locked_protected_count": locked_protected,
        },
        "excluded_by_rules": excluded_by_rules,
        "need_detail_fetch": need_detail_fetch,
        "need_reshoot_urls": need_reshoot_urls,
        "removed": removed_items,
        "unchanged_product_ids": unchanged_ids,
    }


def run_self_test(current_path, master_path):
    with open(current_path, "r", encoding="utf-8") as f:
        current = json.load(f)
    master = load_image_master(master_path)

    simulated = []
    for idx, x in enumerate(current[:-1]):
        simulated.append({
            "product_id": x["product_id"],
            "category": x["category"],
            "sub_region": x.get("sub_region"),
            "title": x["title"],
            "price_min": (x["price_min"] + 50000) if (idx == 0 and x.get("price_min")) else x.get("price_min"),
            "price_raw": x.get("price_raw"),
            "thumbnail_url": x.get("original_thumbnail_url") or x["thumbnail_url"],
            "detail_url": x["detail_url"],
        })
    simulated.extend([
        {
            "product_id": "999991",
            "category": "일본골프",
            "sub_region": "후쿠오카",
            "title": "[테스트] 후쿠오카 신규 명문 3박4일 골프",
            "price_min": 1290000,
            "price_raw": "1,290,000원~",
            "thumbnail_url": "https://media.eoding.com/media/travelagent/1289/imagecontent/new_fukuoka_test.jpg",
            "detail_url": "https://www.howgolf.co.kr/master/999991",
        },
        {
            "product_id": "999992",
            "category": "국내골프",
            "sub_region": "제주",
            "title": "제주 1박 2일 국내골프 테스트",
            "price_min": 350000,
            "price_raw": "350,000원~",
            "thumbnail_url": "https://media.eoding.com/media/test_domestic.jpg",
            "detail_url": "https://www.howgolf.co.kr/master/999992",
        },
    ])

    plan = compute_diff(current, simulated, image_master=master)
    s = plan["summary"]
    assert s["new_count"] == 1, s
    assert s["changed_count"] == 1, s
    assert s["removed_count"] == 1, s
    assert s["excluded_by_rules_count"] == 1, s
    assert s["unchanged_reused_count"] == len(current) - 2, s
    assert s["need_reshoot_urls_count"] == 1, s
    print("SELF_TEST_PASSED:", json.dumps(s, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description="해외 골프상품(howgolf) 증분 수집 목록 비교(Diff) 스크립트")
    parser.add_argument("--listing", help="새로 스캔한 목록 JSON 파일 경로")
    parser.add_argument("--current", default=DEFAULT_CURRENT, help="기존 products.json 경로")
    parser.add_argument("--image-master", default=DEFAULT_IMAGE_MASTER, help="영구 이미지 마스터 JSON 경로")
    parser.add_argument("--out", help="비교 결과 sync_plan.json 저장 경로")
    parser.add_argument("--self-test", action="store_true", help="현재 products.json 대상 자가 검증 실행")
    args = parser.parse_args()

    if args.self_test:
        run_self_test(args.current, args.image_master)
        return

    if not args.listing:
        parser.error("--listing 또는 --self-test 중 하나를 지정해 주세요.")

    with open(args.current, "r", encoding="utf-8") as f:
        current_items = json.load(f)
    with open(args.listing, "r", encoding="utf-8") as f:
        scanned_items = json.load(f)
    master = load_image_master(args.image_master)

    plan = compute_diff(current_items, scanned_items, image_master=master)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(plan, f, ensure_ascii=False, indent=2)
    print(json.dumps(plan["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
