#!/bin/zsh
# Audio-only YouTube collection (2015+) with metadata, Arabic subtitles and a download archive.
# Usage: scripts/youtube.sh CHANNEL_URL [all|names]
#   all   = every video from 2015 on (official / successor channels)
#   names = only titles naming a subject in people.csv (unofficial re-upload channels)
cd "$(dirname "$0")/.."
URL=$1; MODE=${2:-all}
NAMES='(?i)(رائد صلاح|كمال (ال)?خطيب|سليمان (أحمد|اغبارية|إغبارية)|حسام أبو ليل|يوسف الباز|حامد (ا|إ)غبارية|هاشم عبد الرحمن|إبراهيم أبو جابر|خالد زبارقة|مشهور فواز|رائد فتحي|يوسف عواودة|زاهي نجيدات|خيري (ا|إ)سكندر|الحركة الإسلامية)'
FILTER=(--match-filters "upload_date>=${SINCE:-20150101}")
[[ $MODE == names ]] && FILTER=(--match-filters "upload_date>=${SINCE:-20150101} & title~='$NAMES'")
for tab in videos streams shorts; do
  yt-dlp "$URL/$tab" \
    --download-archive logs/yt_done.txt \
    --break-match-filters "upload_date>=${SINCE:-20150101}" "${FILTER[@]}" \
    -f "bestaudio/best" -x --audio-format opus --postprocessor-args "ExtractAudio+ffmpeg_o:-c:a libopus -b:a 32k -ac 1" \
    --write-info-json --write-subs --write-auto-subs --sub-langs "ar" --sub-format vtt \
    --sleep-requests 1 --sleep-interval 4 --max-sleep-interval 10 \
    --ignore-errors --no-overwrites --restrict-filenames \
    -o "archive/_raw/youtube/%(channel_id)s/%(upload_date)s_%(id)s_%(title).80B.%(ext)s" \
    2>>logs/yt_errors.log
done
echo "done $URL"
