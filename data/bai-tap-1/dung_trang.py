"""Dựng index.html từ giao_dien.html, nhúng sẵn ket_qua.json, ket_qua_gd2.json, ket_qua_gd3.json và ket_qua_gd3_nam.json (Giả định 1, 2, 3).

Chạy: python data/bai-tap-1/dung_trang.py (phan_tich.py và phan_tich_gd2.py cũng tự gọi file này)
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    tpl = (HERE / "giao_dien.html").read_text(encoding="utf-8")
    for ten, cho in (("ket_qua.json", "/*__KET_QUA__*/null"), ("ket_qua_gd2.json", "/*__KET_QUA_2__*/null"),
                     ("ket_qua_gd3.json", "/*__KET_QUA_3__*/null"), ("ket_qua_gd3_nam.json", "/*__KET_QUA_3N__*/null")):
        f = HERE / ten
        assert cho in tpl, cho
        tpl = tpl.replace(cho, f.read_text(encoding="utf-8").strip() if f.exists() else "null")
    (HERE / "index.html").write_text(tpl, encoding="utf-8")


if __name__ == "__main__":
    main()
