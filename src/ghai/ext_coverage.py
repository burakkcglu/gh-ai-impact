"""Uzatma örneklemi (data/raw_ext) dosya başına olay sayıları.

Kullanım: python -I src/ghai/ext_coverage.py data/raw_ext results/tables/ext_coverage.csv
"""
import csv, gzip, json, sys, glob
from collections import Counter
from multiprocessing import Pool
T = ["PushEvent", "PullRequestEvent", "PullRequestReviewEvent", "PullRequestReviewCommentEvent", "IssueCommentEvent", "IssuesEvent", "CreateEvent", "WatchEvent"]
def one(p):
    c = Counter(); n = 0
    with gzip.open(p, "rt") as fh:
        for l in fh:
            n += 1; c[json.loads(l)["type"]] += 1
    return [p.split("/")[-1][:-8], n] + [c[t] for t in T]
if __name__ == "__main__":
    files = sorted(glob.glob(sys.argv[1] + "/*/*/*.json.gz"))
    with Pool(8) as pool: rows = pool.map(one, files)
    with open(sys.argv[2], "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["file", "events"] + T); w.writerows(rows)
