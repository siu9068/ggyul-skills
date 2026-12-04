"""Builds the docling-parse sample documents and truth.json (run through build.sh).

One file per condition. truth.json lists, per file, everything a perfect parse must contain:
  texts     sentences that must appear verbatim in the docling body
  tables    data rows (cell lists) that must appear as rows of a Markdown table
  order     strings that must appear in this order
  headings  strings that must come out as Markdown headings (any # count)
  pictures  each picture's numbers: value (exact; `accept` lists other exact spellings that carry the
            same reading, like 2 for x2), label (groups of alternatives, every group must hit), unit;
            a picture with no numbers has "numbers": []
"""

import json
import random
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(sys.argv[1])
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
font = lambda size: ImageFont.truetype(FONT, size)
truth = {}


def num(v):
    return f"{v:,}" if isinstance(v, int) else str(v)


# ---------------------------------------------------------------- pictures
def bar_chart(path, title, unit, cats, vals):
    w, h = 900, 560
    im = Image.new("RGB", (w, h), "white"); d = ImageDraw.Draw(im)
    d.text((40, 24), f"{title} ({unit})", fill="black", font=font(34))
    base, top, bw = 480, 110, 120
    for i, (c, v) in enumerate(zip(cats, vals)):
        x = 110 + i * 190; y = base - int((base - top) * float(v) / max(map(float, vals)))
        d.rectangle([x, y, x + bw, base], fill=(42, 92, 170))
        d.text((x + 60, y - 22), num(v), fill="black", font=font(30), anchor="ms")
        d.text((x + 60, base + 44), c, fill="black", font=font(28), anchor="ms")
    d.line([90, base, w - 40, base], fill="black", width=3)
    im.save(path)


def line_chart(path, title, unit, cats, vals):
    w, h = 900, 520
    im = Image.new("RGB", (w, h), "white"); d = ImageDraw.Draw(im)
    d.text((40, 24), f"{title} ({unit})", fill="black", font=font(34))
    lo, hi, pts = min(vals), max(vals), []
    for i, (c, v) in enumerate(zip(cats, vals)):
        x = 130 + i * 210; y = 420 - int(260 * (v - lo) / (hi - lo))
        pts.append((x, y)); d.text((x, 470), c, fill="black", font=font(28), anchor="ms")
    d.line(pts, fill=(200, 70, 40), width=5)
    for (x, y), v in zip(pts, vals):
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(200, 70, 40))
        d.text((x, y - 22), str(v), fill="black", font=font(30), anchor="ms")
    im.save(path)


def pie_chart(path, title, cats, pcts):
    w, h = 900, 560
    im = Image.new("RGB", (w, h), "white"); d = ImageDraw.Draw(im)
    d.text((40, 24), title, fill="black", font=font(34))
    colors = [(42, 92, 170), (232, 120, 40), (90, 160, 90), (150, 150, 150)]
    start = -90
    for i, p in enumerate(pcts):
        end = start + 360 * p / 100
        d.pieslice([80, 110, 480, 510], start, end, fill=colors[i])
        start = end
    for i, (c, p) in enumerate(zip(cats, pcts)):
        y = 170 + i * 80
        d.rectangle([560, y, 600, y + 40], fill=colors[i])
        d.text((620, y + 2), f"{c} {p}%", fill="black", font=font(32))
    im.save(path)


def table_image(path, header, rows):
    cw, rh = 220, 70
    w, h = cw * len(header) + 40, rh * (len(rows) + 1) + 40
    im = Image.new("RGB", (w, h), "white"); d = ImageDraw.Draw(im)
    for r, row in enumerate([header] + rows):
        for c, v in enumerate(row):
            x, y = 20 + c * cw, 20 + r * rh
            d.rectangle([x, y, x + cw, y + rh], outline="black", width=2,
                        fill=(225, 232, 245) if r == 0 else "white")
            d.text((x + cw // 2, y + rh // 2 + 12), v, fill="black", font=font(30), anchor="ms")
    im.save(path)


def photo(path, size, draw, seed, angle):
    random.seed(seed)
    im = Image.new("RGB", size, (118, 112, 104)); d = ImageDraw.Draw(im)
    for _ in range(size[0] * size[1] // 100):   # grain, so it reads as a photo, not a clean graphic
        x, y = random.randrange(size[0]), random.randrange(size[1]); c = random.randrange(80, 160)
        d.point((x, y), fill=(c, c - 6, c - 12))
    draw(d)
    im = im.rotate(angle, resample=Image.BICUBIC, fillcolor=(118, 112, 104)).filter(ImageFilter.GaussianBlur(1.0))
    im.save(path, quality=85)


def meter(d):
    d.rounded_rectangle([90, 70, 710, 450], 30, fill=(214, 214, 206), outline=(40, 40, 40), width=6)
    d.rectangle([160, 170, 640, 290], fill=(24, 40, 30))
    d.text((190, 182), "04827.3", fill=(150, 240, 160), font=font(84))
    d.text((560, 320), "kWh", fill="black", font=font(40))
    d.text((170, 380), "S/N KE-2291-07", fill="black", font=font(30))


def receipt(d):
    d.rectangle([150, 40, 650, 720], fill=(246, 244, 236))
    lines = [("카페 온새미로", ""), ("아메리카노 x2", "9,000"), ("크로와상 x1", "4,500"),
             ("합계", "13,500"), ("2026-10-12 14:32", "")]
    for i, (a, b) in enumerate(lines):
        y = 90 + i * 110
        d.text((190, y), a, fill=(30, 30, 30), font=font(38))
        if b:
            d.text((610, y), b, fill=(30, 30, 30), font=font(38), anchor="ra")


def price_tag(d):
    d.rounded_rectangle([120, 90, 680, 430], 24, fill=(250, 220, 60), outline=(60, 40, 0), width=5)
    d.text((170, 130), "무선 청소기 V8", fill="black", font=font(40))
    d.text((170, 210), "정가 389,000원", fill=(90, 90, 90), font=font(34))
    d.text((170, 290), "특가 299,000원", fill=(200, 20, 20), font=font(56))


def logo(path):
    im = Image.new("RGB", (360, 160), "white"); d = ImageDraw.Draw(im)
    d.ellipse([20, 20, 140, 140], fill=(232, 120, 40))
    d.text((165, 50), "ACME", fill=(40, 40, 40), font=font(56))
    im.save(path)


def chart_nums(cats, vals, unit, series):
    return [{"value": num(v), "label": [[c]] + ([[series]] if series else []), "unit": unit} for c, v in zip(cats, vals)]


# ---------------------------------------------------------------- shared picture assets
A = OUT / "assets"; A.mkdir(parents=True, exist_ok=True)
Q = ["1분기", "2분기", "3분기", "4분기"]
bar_chart(A / "sales.png", "분기별 매출", "억원", Q, [1240, 1385, 980, 1520])
SALES = {"name": "sales-chart", "numbers": chart_nums(Q, [1240, 1385, 980, 1520], "억원", "매출")}
photo(A / "meter.jpg", (800, 520), meter, 7, 4)
METER = {"name": "meter-photo", "numbers": [
    {"value": "04827.3", "label": [["전력", "검침", "계량", "사용량", "누적"]], "unit": "kWh"},
    {"value": "KE-2291-07", "label": [["S/N", "시리얼", "일련", "제조번호", "serial"]], "unit": ""}]}
logo(A / "logo.png")
LOGO = {"name": "logo", "numbers": []}

# ---------------------------------------------------------------- HTML-based PDFs
CSS = ("body{font-family:'Apple SD Gothic Neo';margin:48px;font-size:15px;line-height:1.6;word-break:keep-all}"
       "table{border-collapse:collapse}td,th{border:1px solid #333;padding:6px 14px}img{display:block;margin:16px 0}")


def html_to_pdf(name, body, extra_css=""):
    html = OUT / f"{name}.html"
    html.write_text(f'<!doctype html><html lang="ko"><meta charset="utf-8"><style>{CSS}{extra_css}</style>{body}</html>',
                    encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={OUT / (name + '.pdf')}", html.as_uri()], capture_output=True, check=True)
    return html


REPORT_TEXTS = [
    "올해 누적 신규 계약은 3,412건으로 전년 같은 기간보다 17.5% 늘었다.",
    "해지율은 -2.3%p 개선됐고 건당 평균 단가는 ₩12,300이다.",
    "분기별 매출은 그림 1과 같다.",
    "본사 전력량계 검침 사진을 첨부한다.",
]
REPORT_BODY = f"""
<img src="assets/logo.png" width="180">
<h1>2026년 3분기 사업 보고서</h1>
<p>{REPORT_TEXTS[0]} {REPORT_TEXTS[1]}</p>
<h2>지역별 판매량</h2>
<table><tr><th>지역</th><th>판매량</th><th>전년 대비</th></tr>
<tr><td>수도권</td><td>5,210</td><td>+8.1%</td></tr>
<tr><td>영남</td><td>4,118</td><td>-1.4%</td></tr>
<tr><td>호남</td><td>2,964</td><td>+0.6%</td></tr></table>
<h2>매출 추이</h2>
<p>{REPORT_TEXTS[2]}</p>
<img src="assets/sales.png" width="520">
<p>그림 1. 분기별 매출</p>
<h2 style="page-break-before:always">설비 점검</h2>
<p>{REPORT_TEXTS[3]}</p>
<img src="assets/meter.jpg" width="420">
<p>그림 2. 전력량계 검침 사진</p>
"""
REPORT_TABLE = [["수도권", "5,210", "+8.1%"], ["영남", "4,118", "-1.4%"], ["호남", "2,964", "+0.6%"]]
html_to_pdf("report", REPORT_BODY)
truth["report.pdf"] = {
    "headings": ["2026년 3분기 사업 보고서", "지역별 판매량", "매출 추이", "설비 점검"],
    "condition": "디지털 PDF 2쪽: 로고, 본문 숫자(음수, %p, 통화), 표, 막대 차트(단위는 그림 안 제목), 사진, 캡션",
    "texts": REPORT_TEXTS, "tables": [REPORT_TABLE],
    "order": ["2026년 3분기 사업 보고서", "지역별 판매량", "매출 추이", "설비 점검"],
    "pictures": [LOGO, SALES, METER]}

M = ["1월", "2월", "3월", "4월"]
line_chart(A / "visits.png", "월별 방문자", "천 명", M, [12.4, 15.1, 13.8, 18.2])
pie_chart(A / "channels.png", "유입 경로 비율", ["검색", "SNS", "직접", "기타"], [42, 31, 18, 9])
TWOCOL_TEXTS = [
    "1분기 방문자는 3월에 잠시 줄었다가 4월에 다시 늘었다.",
    "4월 방문자는 1월보다 46.8% 많았다.",
    "유입 경로는 검색이 가장 크고 SNS가 뒤를 잇는다.",
    "광고비는 월 2,400만 원으로 고정했다.",
]
html_to_pdf("twocol", f"""
<h1>1분기 웹 트래픽 리뷰</h1>
<div style="column-count:2;column-gap:40px">
<p>{TWOCOL_TEXTS[0]} {TWOCOL_TEXTS[1]}</p>
<img src="assets/visits.png" style="width:100%">
<p>그림 1. 월별 방문자</p>
<p>{TWOCOL_TEXTS[2]} {TWOCOL_TEXTS[3]}</p>
<img src="assets/channels.png" style="width:100%">
<p>그림 2. 유입 경로 비율</p>
</div>
<h2>상하반기 비교</h2>
<table><tr><th rowspan="2">지표</th><th colspan="2">2026년</th></tr><tr><th>상반기</th><th>하반기</th></tr>
<tr><td>매출</td><td>4,210</td><td>4,980</td></tr><tr><td>영업이익</td><td>512</td><td>633</td></tr></table>
""")
truth["twocol.pdf"] = {
    "headings": ["1분기 웹 트래픽 리뷰", "상하반기 비교"],
    "condition": "2단 레이아웃 PDF: 단 사이 읽기 순서, 선 차트(소수), 원 차트(%), 병합 머리글 표",
    "texts": TWOCOL_TEXTS, "tables": [[["매출", "4,210", "4,980"], ["영업이익", "512", "633"]]],
    "order": ["1분기 웹 트래픽 리뷰", TWOCOL_TEXTS[0], TWOCOL_TEXTS[2], "상하반기 비교"],
    "pictures": [
        {"name": "visits-line", "numbers": chart_nums(M, [12.4, 15.1, 13.8, 18.2], "천 명", "방문자")},
        {"name": "channels-pie", "numbers": [{"value": f"{p}%", "label": [[c]], "unit": ""}
                                             for c, p in zip(["검색", "SNS", "직접", "기타"], [42, 31, 18, 9])]}]}

table_image(A / "branch_table.png", ["지점", "1월", "2월"], [["강남", "1,204", "1,310"], ["판교", "987", "1,045"],
                                                             ["부산", "765", "802"]])
html_to_pdf("table_image", """
<h1>지점별 월 매출</h1>
<p>아래 표는 회계팀이 이미지로 보내온 자료다.</p>
<img src="assets/branch_table.png" width="560">
<p>단위는 백만 원이다.</p>
""")
# docling's layout model recognizes a table drawn as an image as a table and OCRs its cells, so it is
# docling's to parse (and the proofreader's to correct), not a picture for the number readers.
truth["table_image.pdf"] = {
    "headings": ["지점별 월 매출"],
    "condition": "표가 글자가 아닌 이미지로 붙은 PDF: docling이 표로 인식해 OCR",
    "texts": ["아래 표는 회계팀이 이미지로 보내온 자료다.", "단위는 백만 원이다."],
    "tables": [[["강남", "1,204", "1,310"], ["판교", "987", "1,045"], ["부산", "765", "802"]]],
    "order": ["지점별 월 매출", "아래 표는", "강남", "단위는 백만 원이다."], "pictures": []}

# ---------------------------------------------------------------- scans (bitmap only)
import pypdfium2 as pdfium  # noqa: E402

pdf = pdfium.PdfDocument(str(OUT / "report.pdf"))
pages = [pdf[i].render(scale=200 / 72).to_pil().convert("RGB") for i in range(len(pdf))]
pages[0].save(OUT / "scan.pdf", save_all=True, append_images=pages[1:], resolution=200)
pages[0].save(OUT / "scan.png")
scan_truth = {k: v for k, v in truth["report.pdf"].items()}
truth["scan.pdf"] = dict(scan_truth, condition="스캔 PDF 2쪽(텍스트 레이어 없음, 200dpi): 본문, 표 모두 OCR")
truth["scan.png"] = dict(scan_truth, condition="스캔 페이지 이미지 1장(report 1쪽): 본문, 표 OCR, 페이지 안 차트",
                         texts=REPORT_TEXTS[:3], order=["2026년 3분기 사업 보고서", "지역별 판매량", "매출 추이"],
                         headings=["2026년 3분기 사업 보고서", "지역별 판매량", "매출 추이"],
                         pictures=[LOGO, SALES])

# ---------------------------------------------------------------- photo and chart as the input itself
Image.open(A / "meter.jpg").save(OUT / "meter.jpg", quality=90)
truth["meter.jpg"] = {"condition": "사진 한 장이 입력 파일", "texts": [], "tables": [], "order": [], "pictures": [METER]}
bar_chart(OUT / "chart.png", "분기별 순이익", "억원", Q, [212, 248, 175, 301])
truth["chart.png"] = {"condition": "차트 스크린샷 한 장이 입력 파일(제목에 단위)", "texts": [], "tables": [], "order": [],
                      "pictures": [{"name": "profit-chart", "numbers": chart_nums(Q, [212, 248, 175, 301], "억원", "순이익")}]}

# ---------------------------------------------------------------- DOCX
from docx import Document  # noqa: E402
from docx.shared import Inches  # noqa: E402

photo(A / "receipt.jpg", (800, 800), receipt, 11, -3)
MM = ["7월", "8월", "9월", "10월"]
bar_chart(A / "signups.png", "월별 신규 가입자", "명", MM, [312, 455, 389, 501])
doc = Document()
doc.add_heading("10월 운영 메모", 1)
MEMO_TEXTS = ["이번 달 고객센터 응답 시간은 평균 4.2분으로 지난달보다 0.8분 줄었다.",
              "아래 그림은 월별 신규 가입자 추이다.", "출장 경비 영수증을 첨부한다."]
doc.add_paragraph(MEMO_TEXTS[0])
t = doc.add_table(rows=3, cols=3); t.style = "Table Grid"
for r, row in enumerate([["채널", "문의 수", "해결률"], ["전화", "1,204", "91%"], ["채팅", "2,876", "96.5%"]]):
    for c, v in enumerate(row):
        t.cell(r, c).text = v
doc.add_paragraph(MEMO_TEXTS[1])
doc.add_picture(str(A / "signups.png"), width=Inches(5))
doc.add_paragraph(MEMO_TEXTS[2])
doc.add_picture(str(A / "receipt.jpg"), width=Inches(3))
doc.save(OUT / "memo.docx")
RECEIPT = {"name": "receipt-photo", "numbers": [
                     {"value": "9,000", "label": [["아메리카노"]], "unit": ""},
                     {"value": "4,500", "label": [["크로와상"]], "unit": ""},
                     {"value": "13,500", "label": [["합계"]], "unit": ""},
                     {"value": "x2", "accept": ["2"], "label": [["아메리카노"]], "unit": "", "optional": True},
                     {"value": "x1", "accept": ["1"], "label": [["크로와상"]], "unit": "", "optional": True},
                     {"value": "2026-10-12 14:32", "label": [["일시", "날짜", "시각", "결제", "거래", "발행"]], "unit": "",
                      "alt": ["2026-10-12", "14:32"]}]}
truth["memo.docx"] = {
    "headings": ["10월 운영 메모"],
    "condition": "DOCX: 본문, 표, 내장 차트 이미지, 내장 영수증 사진",
    "texts": MEMO_TEXTS, "tables": [[["전화", "1,204", "91%"], ["채팅", "2,876", "96.5%"]]],
    "order": ["10월 운영 메모", MEMO_TEXTS[1], MEMO_TEXTS[2]],
    "pictures": [{"name": "signups-chart", "numbers": chart_nums(MM, [312, 455, 389, 501], "명", "가입")},
                 RECEIPT]}

Image.open(A / "receipt.jpg").save(OUT / "receipt.jpg", quality=90)
truth["receipt.jpg"] = {"condition": "영수증 사진 한 장이 입력 파일: OCR이 줄을 합쳐도 품목과 금액 짝을 지켜야 함",
                        "texts": [], "tables": [], "order": [], "pictures": [RECEIPT]}

# ---------------------------------------------------------------- PPTX
from pptx import Presentation  # noqa: E402
from pptx.chart.data import CategoryChartData  # noqa: E402
from pptx.enum.chart import XL_CHART_TYPE  # noqa: E402
from pptx.util import Inches as PI  # noqa: E402

photo(A / "price_tag.jpg", (800, 520), price_tag, 3, 2)
bar_chart(A / "rating.png", "앱 평점 추이", "점", M, ["4.1", "4.3", "4.6", "4.8"])
deck = Presentation()
s = deck.slides.add_slide(deck.slide_layouts[5]); s.shapes.title.text = "앱 지표 요약"
tb = s.shapes.add_textbox(PI(0.5), PI(1.4), PI(9), PI(0.6)); tb.text_frame.text = "4월 월간 활성 사용자는 82,500명이다."
s.shapes.add_picture(str(A / "rating.png"), PI(0.8), PI(2.2), width=PI(6))
s = deck.slides.add_slide(deck.slide_layouts[5]); s.shapes.title.text = "플랫폼별 사용자"
tbl = s.shapes.add_table(3, 3, PI(0.8), PI(1.8), PI(7), PI(1.5)).table
for r, row in enumerate([["플랫폼", "MAU", "비중"], ["iOS", "47,300", "57.3%"], ["Android", "35,200", "42.7%"]]):
    for c, v in enumerate(row):
        tbl.cell(r, c).text = v
s = deck.slides.add_slide(deck.slide_layouts[5]); s.shapes.title.text = "행사 매대 사진"
s.shapes.add_picture(str(A / "price_tag.jpg"), PI(1.5), PI(1.8), width=PI(6))
deck.save(OUT / "deck.pptx")
truth["deck.pptx"] = {
    "headings": ["앱 지표 요약", "플랫폼별 사용자", "행사 매대 사진"],
    "condition": "PPTX 3장: 텍스트 상자, 차트 이미지(소수), 네이티브 표, 가격표 사진",
    "texts": ["4월 월간 활성 사용자는 82,500명이다."],
    "tables": [[["iOS", "47,300", "57.3%"], ["Android", "35,200", "42.7%"]]],
    "order": ["앱 지표 요약", "플랫폼별 사용자", "행사 매대 사진"],
    "pictures": [{"name": "rating-chart", "numbers": chart_nums(M, ["4.1", "4.3", "4.6", "4.8"], "점", "평점")},
                 {"name": "price-tag-photo", "numbers": [
                     {"value": "389,000", "label": [["정가"]], "unit": "원"},
                     {"value": "299,000", "label": [["특가"]], "unit": "원"},
                     {"value": "V8", "label": [["모델", "제품", "청소기"]], "unit": "", "optional": True}]}]}

# ---------------------------------------------------------------- XLSX
from openpyxl import Workbook  # noqa: E402
from openpyxl.drawing.image import Image as XImage  # noqa: E402

bar_chart(A / "stock.png", "창고별 재고", "개", ["인천", "평택", "대전", "김해"], [3150, 2780, 1925, 2240])
wb = Workbook(); ws = wb.active; ws.title = "재고"
for row in [["품목", "수량", "단가"], ["모니터", 120, 239000], ["키보드", 340, 45900], ["마우스", 515, 18900]]:
    ws.append(row)
ws.add_image(XImage(str(A / "stock.png")), "E2")
wb.save(OUT / "stock.xlsx")
truth["stock.xlsx"] = {
    "condition": "XLSX: 숫자 셀 표, 시트에 붙은 차트 이미지",
    "texts": [], "tables": [[["모니터", "120", "239000"], ["키보드", "340", "45900"], ["마우스", "515", "18900"]]],
    "order": [],
    "pictures": [{"name": "stock-chart", "numbers": chart_nums(["인천", "평택", "대전", "김해"], [3150, 2780, 1925, 2240],
                                                              "개", "재고")}]}

# ---------------------------------------------------------------- HTML with a local image
bar_chart(A / "margin.png", "분기별 이익률", "%", Q, ["8.2", "9.5", "7.9", "10.4"])
(OUT / "page.html").write_text("""<!doctype html><html lang="ko"><meta charset="utf-8"><body>
<h1>사업부 이익률 현황</h1>
<p>4분기 이익률은 10.4%로 연중 최고였다.</p>
<table><tr><th>사업부</th><th>이익률</th></tr><tr><td>클라우드</td><td>14.2%</td></tr><tr><td>커머스</td><td>6.8%</td></tr></table>
<img src="assets/margin.png" alt="분기별 이익률 차트">
</body></html>""", encoding="utf-8")
truth["page.html"] = {
    "headings": ["사업부 이익률 현황"],
    "condition": "HTML: 로컬 이미지(img src 상대경로), 표",
    "texts": ["4분기 이익률은 10.4%로 연중 최고였다."], "tables": [[["클라우드", "14.2%"], ["커머스", "6.8%"]]],
    "order": ["사업부 이익률 현황"],
    "pictures": [{"name": "margin-chart", "numbers": chart_nums(Q, ["8.2", "9.5", "7.9", "10.4"], "%", "이익률")}]}

for f in ["report.html", "twocol.html", "table_image.html"]:
    (OUT / f).unlink()
(OUT / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{len(truth)} samples in {OUT}: " + ", ".join(truth))
