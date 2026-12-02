# 골프어때 해외 골프상품 카탈로그 (내부 참고용)

`howgolf.co.kr`의 해외 5개 카테고리(`항공패키지`, `일본골프`, `중국골프`, `동남아골프`, `기타지역`) 상품을 전수 수집하여 JSON/CSV 데이터와 정적 웹 카탈로그로 정리한 내부 참고용 저장소입니다. **(비공개 · 외부 배포 금지)**

---

## 1. 수집 개요
- **수집일:** `2026-11-30`
- **출처:** `https://www.howgolf.co.kr`
- **총 수집 상품 수:** **`140개`** *(중복 0건 · 수집 실패 0건)*

| 카테고리 | 상품 수 | 비고 |
|---|---:|---|
| **항공패키지** | 54 | 일본 31 · 중국 11 · 태국 4 · 베트남 2 · 말레이시아 6 |
| **일본골프** | 50 | 가고시마 12 · 오키나와 8 · 구마모토 6 · 나고야 6 · 히로시마 6 · 미야자키 4 · 도쿄/나리타 3 · 미야코지마 3 · 고베 2 *(기타 8개 지역 0)* |
| **동남아골프** | 36 | 말레이시아 14 · 태국 9 · 대만 6 · 필리핀 4 · 베트남 3 *(인도네시아·라오스·미얀마 각 0)* |
| **중국골프** | 0 | 16개 세부지역 모두 항공제외 패키지 0건 *(현재 중국 상품 11개는 `항공패키지 > 중국` 등록)* |
| **기타지역** | 0 | 괌·사이판 등록 상품 없음 |
| **합계** | **140** | `sitemap.xml` 교차 대조 100% 일치 *(국내골프 제외)* |

---

## 2. 수집 방법 및 준수 사항
- Antigravity 내장 브라우저 **단일 탭**으로 화면에 렌더링된 정보만 수집했습니다.
- 페이지 이동 시 **3~6초 랜덤 대기**, 카테고리 전환 시 **30초 휴식** 규칙을 준수했습니다.
- `/api/` 직접 호출 및 `robots.txt` 비허용 경로(`/hotel/`, `/review/`, `/mypage/`, `/login/` 등)는 일절 접근하지 않았습니다.
- 이미지 파일은 다운로드·재업로드하지 않고 원본 URL(`thumbnail_url`, `gallery_urls`)만 기록했습니다.
- 20개 단위로 `data/products.partial.json`에 중간 저장하며 전량 수집을 완료했습니다.

---

## 3. 저장소 구조 (단일 저장소 · 날짜별 누적 관리)
매번 새 저장소/프로젝트를 만들지 않고, 이 저장소(`howgolf-catalog`) 안에 날짜별 폴더로 데이터를 계속 누적합니다.
- `index.html` : 순수 HTML/Vanilla JS 기반 정적 카탈로그 페이지 (상단 **수집일 드롭다운**으로 날짜별 전환 + CSV 다운로드)
- `style.css` : 그린 포인트·화이트 배경·G마켓 산스(Gmarket Sans) 자체 호스팅 웹폰트·반응형 카드 그리드(데스크톱 4열 / 태블릿 2열 / 모바일 1열)
- `assets/fonts/` : G마켓 산스 WOFF2 웹폰트 (`Light` · `Medium` · `Bold`)
- `assets/images/` : 다른 각도(Multi-Angle Reshoot) 대표 썸네일 (`1200×750` WebP · SEO/GEO 시맨틱 영문 파일명 · `D-052`/`D-2026-12-02-02`)
- `assets/gallery/` : 다른 각도 상세 갤러리 이미지 (`1200×750` WebP · SEO/GEO 시맨틱 영문 파일명)
- `data/snapshots.json` : 날짜별 수집 스냅샷 목록(최신순)
- `data/history/YYYY-MM-DD/products.json` : 해당 수집일의 전체 상품 JSON 스냅샷
- `data/history/YYYY-MM-DD/products.csv` : 해당 수집일의 Excel 한글 호환 CSV(UTF-8 BOM)
- `data/products.json` · `data/products.csv` : 항상 최신 수집일 기준 복사본 유지
- `README.md` : 수집 개요 및 데이터 필드 설명

---

## 4. 데이터 필드 설명 (`data/products.json`)

| 필드명 | 타입 | 설명 |
|---|---|---|
| `product_id` | `string` | 상품 상세 URL(`/master/<id>`)에서 추출한 고유 ID |
| `category` | `string` | 사이트 대분류 카테고리명 (`항공패키지`, `일본골프`, `중국골프`, `동남아골프`, `기타지역`) |
| `sub_region` | `string \| null` | 세부 지역명 (예: `가고시마`, `태국`, `오키나와`) |
| `title` | `string` | 사이트에 표시된 상품명 원문 |
| `golf_courses` | `string[]` | 일정표·상세에 표시된 포함 골프장 목록 |
| `rounds` | `string \| null` | 화면에 표시된 라운드/홀 수 (예: `18홀`, `27홀`, `무제한`) |
| `duration` | `string \| null` | 여행 기간 (예: `3박 4일`) |
| `hotel` | `string \| null` | 숙소/호텔명 (화면 미표기 시 `null`) |
| `airline` | `string \| null` | 항공사 및 편명 (`[항공제외]` 또는 미표기 시 `null`) |
| `price_min` | `number \| null` | 원화(KRW) 숫자로 정규화한 최저가 |
| `price_raw` | `string` | 화면에 표시된 가격 원문 텍스트 |
| `departure_dates` | `string[] \| null` | 예약 달력에 표시된 출발 가능 일자 (`YYYY-MM-DD`) |
| `includes` | `string[]` | 포함 사항 목록 |
| `excludes` | `string[]` | 불포함 사항 목록 |
| `badges` | `string[]` | 상품 태그/프로모션 배지 목록 |
| `thumbnail_url` | `string` | 대표 썸네일 원본 이미지 URL |
| `gallery_urls` | `string[]` | 상세 페이지 갤러리 원본 이미지 URL 목록 |
| `detail_url` | `string` | 골프어때 상품 상세 원본 URL |
| `collected_at` | `string` | 수집 시각 (ISO 8601) |

---

## 5. 로컬 실행 방법
```bash
python -m http.server 4199
```
실행 후 브라우저에서 `http://127.0.0.1:4199/` 로 접속하면 카탈로그를 바로 열람할 수 있습니다.
