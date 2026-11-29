# 나일로라 리포트 셀 좌표표

기준 파일: `나일로라_nylora_20260803.xlsx`, `_20260810_1.xlsx`, `_20261012.xlsx` (시트: Comment, Total, directory)

## Total 시트

| 위치 | 내용 | 작성 방법 |
|---|---|---|
| B2 | `MM월` | 리포트 월 |
| B5 | `="[ "&B2&" ] "&O2&" AD Report"` | 수식 유지 |
| B8~G21 | 옛 구글 디스플레이(GDN) 블록 (2014년 값, G20 `#REF!`) | 건드리지 않음 |
| B23 | `M월 Total 운영현황` | 리포트 월 |
| 39행 | 헤더 B 구분 · D 노출 · E 클릭 · F 클릭율 · G 클릭당비용 · H 조회 · I 조회당비용 · J 총비용 · K 전환 · L 전환율 · M 전환당비용 · N 매출 · O ROAS | 고정 |
| 40~43 | Step 01 데이터 칸 | 현재 미사용 |
| 44 | Step 01 Total (수식) | 유지 |
| 45~48 | Step 02 Traffic 데이터 칸 (C46 `동영상(구글)` 라벨 있음) | |
| 49 | Step 02 Total (수식) | 유지 |
| 50 | C `Meta` 헤더 | |
| 51~67 | Meta 캠페인 (비용 많은 순) | |
| 68 | C `Google` 헤더 | |
| 69~71 | Google 캠페인 유형별 | |
| 72~74 | Naver (72행 C=`Naver` 가 데이터 행) | |
| 75 | C `Kakao` 헤더 | |
| 76~79 | Kakao (`비즈보드`) | |
| 80 | Step 03 Total = SUM(50:79) | 유지 |
| 81 | 전체 Total = Step01+02+03 | 유지 |
| B83 | `M월 주별 운영 현황` | 리포트 월 |
| 101 | 주별 헤더 (Week, 요일, D~O 동일) | |
| 102~105 | 지난 4주 (값) | 지난 리포트 103~106의 **계산값**을 한 칸 위로 |
| 106 | 이번 주: B=리포트 월요일, C=`월요일`, D~O = `=D81`… | |
| 107 | 합계 (수식) | 유지 |
| D109·F109 | `=D107-#REF!` 잔여 수식 | 삭제 |

데이터 행 수식 (스크립트가 넣음, r = 행):
- F `=E/D*100` (%), G `=J/E`, I `=J/H`, L `=K/E` (0.00% 서식), M `=J/K`, O `=N/J` — 분모 0이면 빈칸

## Comment 시트

| 셀 | 내용 |
|---|---|
| B2 | `[ M ] Total AD Report Comment` |
| B4 | `M월 (M/D 주간) 매체별 코멘트` |
| C7 | Meta 코멘트 (Q열: 주요 관련 소재) |
| C24 (C24:P25 병합) | 네이버 브랜드검색 |
| C26 | NSA (네이버 검색광고) |
| C28 (C28:S41 병합) | GFA(네이버) |
| C42 (C42:S45 병합) | Google |
| C46 | Google Search Ad (현재 `NA`) |
| C47 (C47:S54 병합) | Kakao |

## directory 시트 (분류 기준)

- Section: DA / SA / video, Device: PC / MO (대부분 MO 노출, PC 캠페인은 별도 표기)
- Step: Step1 인지 · Step2 고려 · Step3 전환
- Media: Facebook, Kakao, NBS(네이버 브랜드검색), Naver_DA, Google, SA, 기타_DA, MobiOn
- Bidding: Auto / CPM / CPC
- 매체별 사용 Step: Facebook·Kakao·Google 1,2,3 / NBS·SA 2,3 / Naver_DA·기타_DA 1,2 / Naver_GFA·MobiOn 2
- NBS는 전월 노출량에 따른 과금, MobiOn은 월 30만원 루틴

## 과거 리포트에서 발견된 문제 (재발 방지)

- 클릭율이 Meta·Kakao는 %, Google은 비율로 섞여 있었다 → 스크립트 수식으로 통일
- 10/12 Naver 행에 F(클릭율)=437, G(클릭당비용)=3.61로 뒤바뀌어 있었다
- 10/12 Google 검색 행: 전환 0인데 전환당비용 9,461(=전환 34 기준) → 화면의 여러 전환 열이 섞임. 구매 전환만 쓸 것
- Google 행 I열에 조회당비용 대신 조회율이 들어가 있었다
- `26 전환 upper Traffic&sov` 가 주마다 Step 02 / Step 03을 오갔다
