import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import china_cninfo as c  # noqa: E402

MOUTAI = """七、 近三年主要会计数据和财务指标
(一) 主要会计数据
单位：元 币种：人民币
主要会计数据 2024年 2023年 2022年
期增减
营业收入 170,899,152,276.34 147,693,604,994.14 15.71 124,099,843,771.99
归属于上市公司股东的净
86,228,146,421.62 74,734,071,550.75 15.38 62,717,467,870.12
利润
总资产 298,944,579,918.70 272,699,660,092.25 9.62 254,500,826,096.02
股本 1,256,197,800.00 1,256,197,800.00 1,256,197,800.00
基本每股收益（元／股） 68.64 59.49 15.38 49.93"""

ICBC = """财务数据
2024 2023 2022
全年经营成果（人民币百万元）
营业收入 821,803 843,070 875,734
归属于母公司股东的净利润 365,863 363,993 361,132
资产总额 48,821,746 44,697,079 39,610,146"""

BYD = """主要会计数据和财务指标
单位：元
营业收入 777,102,455,000.00 602,315,354,000.00 29.02
基本每股收益（元/股） 13.84 10.32 34.11"""


def _jw(text, jahr=2024):
    r, e, a, p = c.kennzahlen_aus_text([(5, text)])
    return c.jahreswerte(r, jahr, e, a), e


def test_mehrzeilige_beschriftung_und_prozentspalte():
    jw, e = _jw(MOUTAI)
    assert e == "元"
    assert jw["gewinn"] == {2024: 86228146421.62, 2023: 74734071550.75, 2022: 62717467870.12}
    assert jw["aktien_ausgegeben"][2022] == 1256197800.0   # Grundkapital ohne Prozentspalte
    assert jw["eps_unv"] == {2024: 68.64, 2023: 59.49, 2022: 49.93}


def test_bank_ohne_prozentspalte_und_millionen():
    jw, e = _jw(ICBC)
    assert e == "百万元"
    assert jw["umsatz"][2022] == 875734e6 and jw["bilanzsumme"][2024] == 48821746e6


def test_drei_zahlen_mit_prozent_kein_vorvorjahr():
    jw, _ = _jw(BYD)
    assert 2022 not in jw["umsatz"] and 2022 not in jw["eps_unv"]


def test_angepasst_nur_laufend_und_vorjahr():
    r = {"umsatz": {"werte": [1028925, 913789, 12.6, 1110568, 880355], "seite": 1, "zeile": "营业收入"}}
    jw = c.jahreswerte(r, 2024, "百万元", True)
    assert set(jw["umsatz"]) == {2024, 2023}


def test_dividende_rangfolge_und_zwischendividende():
    seiten = [(9, "派发了自2024年1月1日至2024年6月30日期间的现金股息，每10股人民币1.434元（含税）"),
              (10, "建议派发2024年度末期普通股现金股息每10股人民币3.080元")]
    assert c.dividende_aus_text(seiten)[0] == 0.308
    assert c.dividende_aus_text([(12, "全年股息每股现金人民币2.55元")])[3] == "Jahresdividende"
    assert c.dividende_aus_text([(2, "向全体股东每10股派发现金红利276.24元（含税）")])[0] == 27.624
    assert c.dividende_aus_text([(2, "本年度不进行利润分配")]) is None
