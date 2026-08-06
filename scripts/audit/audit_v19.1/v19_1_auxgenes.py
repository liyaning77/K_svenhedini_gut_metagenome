#!/usr/bin/env python3
# Faithful replication of run_dbcan's CGC auxiliary-gene stage (TF/STP/TC), which native never
# produces if we hand off before eCAMI (that stage runs after eCAMI). Same DBs, same params.
# Usage: v19_1_auxgenes.py <uniInput> <dbDir> <outDir> <cpu>
import sys, os
from subprocess import call
from dbcan_cli import hmmscan_parser
uni, dbDir, outDir, cpu = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
if not dbDir.endswith("/"): dbDir+="/"
if not outDir.endswith("/"): outDir+="/"
os.makedirs(outDir, exist_ok=True)

# absolute diamond path (NOT on the cron/watchdog minimal PATH); same binary native run_dbcan uses
DIAMOND="/share/Software/miniforge3/bin/diamond"
if not os.path.exists(DIAMOND):
    from shutil import which as _w; DIAMOND=_w("diamond") or DIAMOND

def done(p): return os.path.exists(p) and os.path.getsize(p) > 0

def runHmmScan(db_name, ev, cov):
    out=f"{outDir}{db_name}.out"
    if done(out): print(f"  {db_name}.out exists -> skip (idempotent)"); return
    hraw=f"{outDir}h{db_name}.out"
    rc=call(['hmmscan','--domtblout',hraw,'--cpu',str(cpu),'-o','/dev/null',
             f"{dbDir}{db_name}.hmm", uni])
    if rc!=0: sys.exit(f"hmmscan {db_name} rc={rc}")
    parsed=hmmscan_parser.run(input_file=hraw, eval_num=ev, coverage=cov)
    open(out,"w").write(parsed)
    if os.path.exists(hraw): os.remove(hraw)

# run_dbcan defaults: tf 1e-4/0.35, stp 1e-4/0.3 (idempotent: skips completed sub-steps)
runHmmScan("tf-1", 1e-4, 0.35)
runHmmScan("tf-2", 1e-4, 0.35)
runHmmScan("stp",  1e-4, 0.3)
# tp (TC) diamond vs tcdb, e 1e-10, k1 — absolute diamond path
if done(f"{outDir}tp.out"):
    print("  tp.out exists -> skip (idempotent)")
else:
    rc=call(f"{DIAMOND} blastp -d {dbDir}tcdb.dmnd -e 1e-10 -q {uni} -k 1 -p {cpu} -o {outDir}tp.out -f 6",
            shell=True)
    if rc!=0: sys.exit(f"tp diamond rc={rc}")
for f in ("tf-1.out","tf-2.out","stp.out","tp.out"):
    print(f"  {f}: {sum(1 for _ in open(outDir+f))} lines")
print("AUX DONE")
