import glob, json, os
files = glob.glob("results/transcripts/**/*.json", recursive=True)
d = json.load(open(max(files, key=os.path.getmtime)))
for e in d["transcript"]:
    if "tool" in e:
        print(e["step"], e["tool"], str(e["args"])[:110])
        print("    ->", e["output"][:130].replace("\n", " | "))
    else:
        print(e["step"], "SAYS", e["model_text"][:160].replace("\n", " "))
print("\nFINAL DIFF")
print(d["diff"] or "(no changes)")
print("\nTEST OUTPUT TAIL")
print(d["test_output_tail"][-500:])
