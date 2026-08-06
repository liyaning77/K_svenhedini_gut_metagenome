#!/usr/bin/env bash
# STEP 8 (production classifier, part a) — fetch targeted library over HTTPS.
#
# v16 specifies `kraken2-build --download-library`. That is IMPOSSIBLE on this host:
#   rsync://ftp.ncbi.nlm.nih.gov -> connection refused
#   ftp://ftp.ncbi.nlm.nih.gov   -> blocked
#   kraken2-build has no HTTPS transport.
# HTTPS to /genomes/ works. This script reproduces exactly what kraken2's
# rsync_from_ncbi.pl does (fetch *_genomic.fna.gz, prepend kraken:taxid|<taxid>|),
# differing only in transport. USER-APPROVED. Logged as a deviation.
set -euo pipefail

PROJ=/ifs1/User/liyaning/kuanfulong1
SRC=$PROJ/ref/k2_targeted_src
MAN=$PROJ/manifest/step8_prod_classifier_provenance.tsv
NPAR=8

mkdir -p "$SRC"/{raw,tagged} "$PROJ/logs"
mlog() { printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "STEP8_PROD_DB" "$1" "$2" >> "$MAN"; }
[ -s "$MAN" ] || printf 'utc_timestamp\tstep\tkey\tvalue\n' > "$MAN"

mlog fetch_started "$(date -u +%FT%TZ)"
mlog DEVIATION "kraken2-build --download-library unusable (rsync refused, FTP blocked); manual HTTPS mirror + --add-to-library, user-approved"
mlog path_decision "Path B (dual-pass + precedence): k2_standard_20240904 has no library/ and is root-owned read-only"
mlog arthropod_set "GCF_000001215.4 D.melanogaster; GCF_021134715.1 D.pulex; GCF_031307605.1 T.castaneum (user-selected)"
mlog myriapoda_note "RefSeq invertebrate contains NO Myriapoda; host GCA_013389785.1 is sole millipede anchor"

# ---------------------------------------------------------------- one accession
fetch_one() {
  local taxid="$1" ftp_path="$2" outdir="$3"
  local base; base=$(basename "$ftp_path")
  local url="${ftp_path}/${base}_genomic.fna.gz"
  local gz="$outdir/raw/${base}_genomic.fna.gz"
  local tagged="$outdir/tagged/${base}.fa"

  [ -s "$tagged" ] && return 0   # idempotent / resumable

  for attempt in 1 2 3; do
    if curl -fsSL --retry 3 --retry-delay 5 --connect-timeout 30 -C - -o "$gz" "$url" 2>/dev/null; then
      if zcat -t "$gz" 2>/dev/null || gzip -t "$gz" 2>/dev/null; then
        zcat "$gz" | sed "s/^>/>kraken:taxid|${taxid}|/" > "$tagged"
        rm -f "$gz"
        return 0
      fi
    fi
    rm -f "$gz"; sleep $((attempt * 5))
  done
  echo "FETCH_FAIL	$taxid	$url" >> "$outdir/fetch_failures.tsv"
  return 1
}
export -f fetch_one

# ---------------------------------------------------------------- RefSeq libraries
for lib in fungi protozoa plant; do
  echo "[step8a] === library: $lib ==="
  SUMM="$SRC/${lib}_assembly_summary.txt"
  curl -fsSL -o "$SUMM" "https://ftp.ncbi.nlm.nih.gov/genomes/refseq/$lib/assembly_summary.txt"
  mlog "${lib}_assembly_summary_md5" "$(md5sum "$SUMM" | cut -d' ' -f1)"
  mlog "${lib}_assembly_summary_fetched" "$(date -u +%FT%TZ)"

  LIBDIR="$SRC/$lib"; mkdir -p "$LIBDIR"/{raw,tagged}
  # col6 = taxid, col20 = ftp_path
  awk -F'\t' '!/^#/ && $20!="" && $20!="na" {print $6"\t"$20}' "$SUMM" > "$LIBDIR/targets.tsv"
  N=$(wc -l < "$LIBDIR/targets.tsv")
  mlog "${lib}_assemblies_targeted" "$N"
  echo "[step8a] $lib: $N assemblies, ${NPAR}-way parallel fetch ..."

  awk -F'\t' -v d="$LIBDIR" '{print $1"\t"$2"\t"d}' "$LIBDIR/targets.tsv" \
    | xargs -P $NPAR -n 3 bash -c 'fetch_one "$0" "$1" "$2" || true'

  GOT=$(ls "$LIBDIR/tagged" | wc -l)
  FAILED=$(wc -l < "$LIBDIR/fetch_failures.tsv" 2>/dev/null || echo 0)
  mlog "${lib}_assemblies_fetched" "$GOT / $N"
  mlog "${lib}_assemblies_failed" "$FAILED"
  echo "[step8a] $lib: fetched $GOT / $N (failed $FAILED)"
  if [ "$GOT" -eq 0 ]; then echo "[step8a] FATAL: $lib fetched nothing" >&2; exit 1; fi
done

# ---------------------------------------------------------------- arthropods (user-selected)
echo "[step8a] === arthropods ==="
ARTH="$SRC/arthropoda"; mkdir -p "$ARTH"/{raw,tagged}
INV="$SRC/invertebrate_assembly_summary.txt"
curl -fsSL -o "$INV" "https://ftp.ncbi.nlm.nih.gov/genomes/refseq/invertebrate/assembly_summary.txt"
mlog invertebrate_assembly_summary_md5 "$(md5sum "$INV" | cut -d' ' -f1)"

: > "$ARTH/targets.tsv"
for acc in GCF_000001215.4 GCF_021134715.1 GCF_031307605.1; do
  row=$(awk -F'\t' -v a="$acc" '!/^#/ && $1==a {print $6"\t"$20"\t"$8}' "$INV" | head -1)
  [ -n "$row" ] || { echo "[step8a] FATAL: $acc not found in invertebrate summary" >&2; exit 1; }
  echo "$row" | cut -f1,2 >> "$ARTH/targets.tsv"
  mlog "arthropod_${acc}" "taxid=$(echo "$row"|cut -f1) organism=$(echo "$row"|cut -f3)"
done
awk -F'\t' -v d="$ARTH" '{print $1"\t"$2"\t"d}' "$ARTH/targets.tsv" \
  | xargs -P 3 -n 3 bash -c 'fetch_one "$0" "$1" "$2" || true'
AG=$(ls "$ARTH/tagged" | wc -l)
[ "$AG" -eq 3 ] || { echo "[step8a] FATAL: expected 3 arthropod genomes, got $AG" >&2; exit 1; }
mlog arthropods_fetched "$AG / 3"

# ---------------------------------------------------------------- host, human, phix (local)
echo "[step8a] === host / human / phix (local sources) ==="
LOC="$SRC/local"; mkdir -p "$LOC"

# Taxids parsed from NCBI assembly reports, never guessed.
HOST_TAXID=$(grep -iE "^# Taxid:" "$PROJ/ref/downloads/host_assembly_report.txt" | awk '{print $3}')
[ -n "$HOST_TAXID" ] || { echo "[step8a] FATAL: could not parse host taxid" >&2; exit 1; }
PHIX_TAXID=2886930   # parsed from GCF_000819615.1 assembly_report (# Taxid:)
HUMAN_TAXID=9606

sed "s/^>/>kraken:taxid|${HOST_TAXID}|/"  "$PROJ/ref/GCA_013389785.1.fna" > "$LOC/host.fa"
sed "s/^>/>kraken:taxid|${PHIX_TAXID}|/"  "$PROJ/ref/phix_NC_001422.1.fa" > "$LOC/phix.fa"
sed "s/^>/>kraken:taxid|${HUMAN_TAXID}|/" /ifs1/Database/human/Homo_sapiens.GRCh38.dna.primary_assembly.fa > "$LOC/human.fa"

mlog host_taxid "$HOST_TAXID (Helicorthomorpha holstii, parsed from assembly_report)"
mlog phix_taxid "$PHIX_TAXID (Escherichia phage phiX174, parsed from assembly_report)"
mlog human_taxid "$HUMAN_TAXID (local Ensembl GRCh38 primary assembly)"
mlog human_source "/ifs1/Database/human/Homo_sapiens.GRCh38.dna.primary_assembly.fa (local; avoids 1GB re-download)"

mlog fetch_finished "$(date -u +%FT%TZ)"
mlog staged_bytes "$(du -sb "$SRC" | cut -f1)"
echo "[step8a] DONE — libraries staged under $SRC"
