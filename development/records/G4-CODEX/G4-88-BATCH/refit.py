from batch import raw,cfg,root,planar,json
rows=planar.generate(raw,cfg,root/"refit",43,print,region_id=1)
print(rows[0]["grade_distribution"]["passed"])
(root/"refit.json").write_text(json.dumps(rows))
