from pathlib import Path
src=Path("research/g2_chatgpt/board_edit.py").read_text("utf8").split('if __name__')[0]
exec(src.replace('if state["hard"] or check["violations"]:', 'if poly.area>700000: print(round(poly.area),state["grade"],state["hard"],state["measure"].effective_edge_count,check["violations"])\n        if state["hard"] or check["violations"]:'.replace(chr(10),chr(10))))
exec((Path(__file__).parent/"merge.py").read_text("utf8").replace("from board_edit import edit","").replace('    poly=Polygon','    if sum(errors.values())>8:break\n    poly=Polygon'))
