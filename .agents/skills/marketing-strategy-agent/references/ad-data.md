# 광고 데이터 정규화

CSV는 UTF-8(BOM 허용), 첫 행은 아래 영문 헤더를 사용한다. 원본 열을 의미를 확인한 뒤 매핑한다. 다른 원본 단위나 정의를 추측해 매핑하지 않는다.

필수 헤더:

```csv
date,account,platform,campaign,currency,conversion_event,attribution_window,vat_basis,spend,impressions,clicks,conversions,revenue
```

- `date`: 집행일 `YYYY-MM-DD`. 기간 합계만 있으면 일별로 분해해 만들지 말고 원본을 별도 분석한다.
- `account`: 광고주와 광고 계정을 식별하는 값. 다른 광고주는 별도 파일을 권장한다.
- `platform`, `campaign`: 매체와 캠페인 식별자. 캠페인 ID를 우선 사용한다.
- `currency`: `KRW`, `USD` 등. 환율 정보 없이 합치지 않는다.
- `conversion_event`: `purchase`, `lead` 등 실제 전환 정의. 매체의 전체 전환을 구매로 이름만 바꾸지 않는다.
- `attribution_window`: `7d_click_1d_view`처럼 실제 설정. 미확인은 `unknown`.
- `vat_basis`: `included`, `excluded`, `unknown`.
- 마지막 5개 열: 숫자만 사용한다. 천 단위 구분자·통화 기호를 제거한다. 결측은 빈 문자열이며 0은 관측된 0이다. 음수 조정/환불 자료는 이 계산기로 처리하지 말고 별도 검토한다.

한 행은 하루·계정·매체·캠페인·통화·전환 기준·기여 기간·VAT 기준의 합계이다. 광고그룹이나 소재별 원본은 이 단위로 먼저 합산한다. 같은 키가 두 번 나오면 계산기는 오류로 중단한다. 전체/소계 행을 넣지 않는다.

계산기는 계정·통화·전환 기준·기여 기간·VAT 기준별로 나눈 뒤 매체/캠페인별 합계와 전체 합계를 반환한다. 날짜는 최소/최대와 실제 포함 일수를 함께 표시한다. 빈 날짜를 0 집행으로 단정하지 않는다. 매체 전체 합계의 전환/매출에는 중복 기여가 남을 수 있다.

계산식:

| 지표 | 식 | 단위 |
|---|---|---|
| CTR | 클릭 / 노출 × 100 | % |
| CPC | 비용 / 클릭 | 통화/클릭 |
| CPM | 비용 / 노출 × 1,000 | 통화/천 회 |
| CVR | 전환 / 클릭 × 100 | % |
| CPA | 비용 / 전환 | 통화/전환 |
| ROAS | 매출 / 비용 | 배수 |

분모가 0이거나 구성 지표에 결측이 있으면 `null`이다. 합계에 필요한 열이 한 행이라도 결측이면 그 열의 합계도 `null`이며 경고를 남긴다. 매출 미제공을 ROAS 0으로 해석하지 않는다. 전환은 기여 모델에 따라 소수일 수 있다.

사용:

```powershell
node .agents/skills/marketing-strategy-agent/scripts/summarize-ads.mjs inputs/ads.csv reports/ads-summary.json
node --test .agents/skills/marketing-strategy-agent/scripts/summarize-ads.test.mjs
```

CSV가 두 광고주를 포함해도 결과를 계정별로 분리하며 전략 문서도 광고주별로 작성한다. `unknown` 기준이 포함되면 비교와 예산 확대 판단의 한계로 보고한다.
