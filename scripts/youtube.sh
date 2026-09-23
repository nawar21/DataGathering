#!/bin/zsh
# Text-only YouTube collection: captions (Arabic) + metadata, no audio/video.
# Usage: SINCE=20140101 scripts/youtube.sh CHANNEL_URL [all|names]
#   all   = every video since SINCE (official / successor channels)
#   names = only titles naming a subject in people.csv (unofficial re-upload channels)
cd "$(dirname "$0")/.."
URL=$1; MODE=${2:-all}; SINCE=${SINCE:-20140101}
NAMES='(?i)(رائد صلاح|كمال (ال)?خطيب|سليمان (أحمد|اغبارية|إغبارية)|حسام أبو ليل|يوسف الباز|حامد (ا|إ)غبارية|هاشم عبد الرحمن|إبراهيم أبو جابر|خالد زبارقة|مشهور فواز|رائد فتحي|يوسف عواودة|زاهي نجيدات|خيري (ا|إ)سكندر|الحركة الإسلامية)'
FILTER=(--match-filters "upload_date>=$SINCE")
[[ $MODE == names ]] && FILTER=(--match-filters "upload_date>=$SINCE & title~='$NAMES'")
for tab in videos streams shorts; do
  yt-dlp "$URL/$tab" \
    --download-archive logs/yt_done.txt \
    --break-match-filters "upload_date>=$SINCE" "${FILTER[@]}" \
    --skip-download --write-info-json --no-write-playlist-metafiles \
    --write-subs --write-auto-subs --sub-langs "ar" --sub-format vtt \
    --force-write-archive \
    --sleep-requests 1 --sleep-interval 3 --max-sleep-interval 8 \
    --ignore-errors --restrict-filenames \
    -o "archive/_tmp/yt/%(id)s.%(ext)s" \
    2>>logs/yt_errors.log
done
echo "done $URL"
