#!/usr/bin/env python3
"""나일로라 주간 광고 리포트(Total 시트) 작성기.

지난주 리포트 파일을 양식으로 삼아 이번 주 리포트를 만든다.
  - Total 시트 매체/캠페인 행에 원천 지표 6개(노출·클릭·조회·총비용·전환·매출)를 넣고
    파생 지표 6개는 일관된 단위의 수식으로 채운다.
  - 주별 운영 현황 표를 한 칸씩 올리고 이번 주 행을 Total에 연결한다.
  - 제목/월 라벨과 Comment 시트 제목을 갱신하고, 코멘트 JSON이 있으면 채운다.

사용법:
  python3 fill_weekly_report.py --prev 지난주.xlsx --data input.csv \
      --report-date 2026-10-19 --out 나일로라_nylora_20261019.xlsx [--comments comments.json]

input.csv 열 (UTF-8, 헤더 필수):
  step,media,label,impressions,clicks,views,cost,conversions,revenue
  - step: 1 | 2 | 3
  - media: Meta | Google | Naver | Kakao | 기타   (step 3에서만 의미 있음)
  - label: C열에 표시할 이름 (Meta는 캠페인명, Google은 '실적 최대화'/'검색' 등)
  - 숫자 칸은 비워도 된다(없으면 빈칸). 비용·매출은 원 단위, VAT 처리는 SKILL.md 규칙대로 미리 맞춘다.

comments.json 예: {"Meta": "...", "Naver 브랜드검색": "...", "NSA": "...", "GFA": "...",
                   "Google": "...", "Google Search Ad": "...", "Kakao": "..."}
"""
import argparse, csv, datetime as dt, json, sys
import openpyxl

# ---- 양식 좌표 (references/workbook-mapping.md 와 동일하게 유지) ----
SLOTS = {
    ('1', None):     list(range(40, 44)),   # Step 01
    ('2', None):     list(range(45, 49)),   # Step 02 Traffic
    ('3', 'Meta'):   list(range(51, 68)),   # 50행은 'Meta' 헤더
    ('3', 'Google'): list(range(69, 72)),   # 68행은 'Google' 헤더
    ('3', 'Naver'):  list(range(72, 75)),   # 72행 C='Naver' 자체가 데이터 행
    ('3', 'Kakao'):  list(range(76, 80)),   # 75행은 'Kakao' 헤더
    ('3', '기타'):    [77, 78, 79],          # Kakao 뒤 남는 칸 공유 (충돌 시 오류)
}
HEADER_ROWS = {50: 'Meta', 68: 'Google', 75: 'Kakao'}
RAW = {'impressions': 'D', 'clicks': 'E', 'views': 'H', 'cost': 'J', 'conversions': 'K', 'revenue': 'N'}
COMMENT_CELLS = {'Meta': 'C7', 'Naver 브랜드검색': 'C24', 'NSA': 'C26', 'GFA': 'C28',
                 'Google': 'C42', 'Google Search Ad': 'C46', 'Kakao': 'C47'}
WEEK_FIRST, WEEK_LAST = 102, 106
FMT_INT = '#,##0'


def derived(r):
    """행 r의 파생 지표 수식. 단위는 Total(81행) 수식과 동일하게 맞춘다.
    F 클릭률 = %값(×100), L 전환율 = 비율(0.00% 서식), O ROAS = 배수."""
    return {
        'F': (f'=IF(ISERROR(E{r}/D{r}),"",E{r}/D{r}*100)', '0.00'),
        'G': (f'=IF(ISERROR(J{r}/E{r}),"",J{r}/E{r})', FMT_INT),
        'I': (f'=IF(ISERROR(J{r}/H{r}),"",J{r}/H{r})', FMT_INT),
        'L': (f'=IF(ISERROR(K{r}/E{r}),"",K{r}/E{r})', '0.00%'),
        'M': (f'=IF(ISERROR(J{r}/K{r}),"",J{r}/K{r})', FMT_INT),
        'O': (f'=IF(ISERROR(N{r}/J{r}),"",N{r}/J{r})', '0.00'),
    }


def num(v):
    v = (v or '').replace(',', '').strip()
    if v == '':
        return None
    f = float(v)
    return int(f) if f.is_integer() else f


def load_rows(path):
    with open(path, encoding='utf-8-sig') as fh:
        rows = list(csv.DictReader(fh))
    need = {'step', 'media', 'label', *RAW}
    miss = need - set(rows[0].keys() if rows else need)
    if miss:
        sys.exit(f'input.csv 열 누락: {sorted(miss)}')
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prev', required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--report-date', required=True, help='리포트 기준 월요일 YYYY-MM-DD')
    ap.add_argument('--out', required=True)
    ap.add_argument('--comments')
    a = ap.parse_args()

    rdate = dt.date.fromisoformat(a.report_date)
    if rdate.weekday() != 0:
        sys.exit(f'--report-date 는 월요일이어야 함: {rdate}')
    period = (rdate - dt.timedelta(days=7), rdate - dt.timedelta(days=1))

    wb = openpyxl.load_workbook(a.prev)
    cached = openpyxl.load_workbook(a.prev, data_only=True)['Total']
    ws = wb['Total']

    # 1) 주별 표: 지난 리포트 103~106행 값을 102~105행으로 (106행 = 지난주 Total 계산값)
    for dst in range(WEEK_FIRST, WEEK_LAST):
        src = dst + 1
        for col in range(2, 16):
            v = cached.cell(src, col).value
            if v is None and src == WEEK_LAST and col >= 4:
                sys.exit('지난 리포트의 106행 계산값이 비어 있음: 엑셀에서 열어 저장(재계산)한 파일을 --prev 로 주세요.')
            ws.cell(dst, col).value = v
    ws.cell(WEEK_LAST, 2).value = dt.datetime(rdate.year, rdate.month, rdate.day)
    ws.cell(WEEK_LAST, 3).value = '월요일'
    for col in 'DEFGHIJKLMNO':
        ws[f'{col}{WEEK_LAST}'] = f'={col}81'

    # 2) 데이터 슬롯 비우기
    for slots in SLOTS.values():
        for r in slots:
            for col in 'CDEFGHIJKLMNO':
                if r == 72 and col == 'C':
                    continue
                ws[f'{col}{r}'].value = None
    for r, name in HEADER_ROWS.items():
        ws[f'C{r}'] = name

    # 3) 데이터 배치
    groups = {}
    for row in load_rows(a.data):
        step = row['step'].strip()
        media = row['media'].strip() or None
        key = (step, None) if step in ('1', '2') else (step, media)
        if key not in SLOTS:
            sys.exit(f'알 수 없는 step/media 조합: {key}')
        groups.setdefault(key, []).append(row)
    used = set()
    for key, rows in groups.items():
        if key == ('3', 'Meta'):  # 비용 많은 순
            rows.sort(key=lambda x: num(x['cost']) or 0, reverse=True)
        free = [r for r in SLOTS[key] if r not in used]
        if len(rows) > len(free):
            sys.exit(f'{key} 행 수 {len(rows)}개가 양식 칸 {len(free)}개를 넘음: 양식 확장 필요')
        for r, row in zip(free, rows):
            used.add(r)
            label = row['label'].strip()
            ws[f'C{r}'] = ('Naver' + (f' {label}' if label and label != 'Naver' else '')) if r == 72 else label
            for k, col in RAW.items():
                ws[f'{col}{r}'] = num(row[k])
                ws[f'{col}{r}'].number_format = '#,##0.##' if k == 'conversions' else FMT_INT
            for col, (f, fmt) in derived(r).items():
                ws[f'{col}{r}'] = f
                ws[f'{col}{r}'].number_format = fmt

    # 4) 표 아래 떠 있는 깨진 수식(#REF!) 제거. 상단 G20(옛 GDN 블록)은 건드리지 않는다.
    for c in ('D109', 'F109'):
        if isinstance(ws[c].value, str) and '#REF!' in ws[c].value:
            ws[c] = None

    # 5) 라벨
    m = rdate.month
    ws['B2'] = f'{m:02d}월'
    ws['B23'] = f'{m}월 Total 운영현황'
    ws['B83'] = f'{m}월 주별 운영 현황'
    cm = wb['Comment']
    cm['B2'] = f'[ {m} ] Total AD Report Comment'
    cm['B4'] = f'{m}월 ({m}/{rdate.day} 주간) 매체별 코멘트  ※ 집계기간 {period[0]:%m/%d}~{period[1]:%m/%d}'
    if a.comments:
        with open(a.comments, encoding='utf-8') as fh:
            for k, text in json.load(fh).items():
                if k not in COMMENT_CELLS:
                    sys.exit(f'알 수 없는 코멘트 키: {k} (가능: {list(COMMENT_CELLS)})')
                cm[COMMENT_CELLS[k]] = text

    wb.save(a.out)
    print(f'저장: {a.out}  (집계기간 {period[0]}~{period[1]}, 데이터 행 {len(used)}개)')


if __name__ == '__main__':
    main()
