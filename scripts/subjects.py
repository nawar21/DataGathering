"""Which corpus items are the primary subjects' own words (authored or delivered), and of what type.

Shared by esch_scan.py (analysis) and build_site.py (website / own-words index).
"""
import re

from build_corpus import norm

SALAH = re.compile(norm(r"رائد صلاح"))
KHATIB = re.compile(norm(r"كمال (ال)?خطيب"))
SERMON = re.compile(norm(r"خطب[ةه]|خطبه|صلا[ةه] الجمع[ةه]|العيد"))
INTERVIEW = re.compile(norm(r"مقابل[ةه]|لقاء|حوار|شهادتي|بودكاست|ضيف|يتحدث|يكشف|في حديث"))
SPEECH = re.compile(norm(r"كلم[ةه]|محاضر[ةه]|درس|ندو[ةه]|مهرجان|موعظ[ةه]|خاطر[ةه]|مؤتمر|تصريح|رسال[ةه]"))


def video_type(title):
    t = norm(title or "")
    if SERMON.search(t):
        return "sermon"
    if INTERVIEW.search(t):
        return "interview"
    if SPEECH.search(t):
        return "speech / lecture"
    return None


def own_item(row):
    """Return (person, venue, type) if the item is the subject's own words, else (None, None, None).

    person: "Raed Salah" | "Kamal Khatib"; venue: article | sermon/video | telegram | pre-ban web.
    """
    f, author = row["file"], row["author"] or ""
    title = norm(row["title"] or "")
    if f.startswith("mawteni48/"):
        if KHATIB.search(norm(author)):
            return "Kamal Khatib", "article", "article"
        if SALAH.search(norm(author)):
            return "Raed Salah", "article", "article"
        return None, None, None
    if f.startswith("youtube/KamalKhateb/"):  # his official channel: everything is his
        vt = video_type(row["title"])
        if "مقطع قصير" in title:
            vt = "short clip"
        return "Kamal Khatib", "sermon/video", vt or "video"
    if f.startswith("telegram/kamalkhatib/"):
        return "Kamal Khatib", "telegram", "telegram"
    if f.startswith(("youtube/", "wayback/")):
        vt = video_type(row["title"])
        if not vt:  # a title that only names him is usually news about him, not his own words
            return None, None, None
        venue = "sermon/video" if f.startswith("youtube/") else "pre-ban web"
        s, k = SALAH.search(title), KHATIB.search(title)
        if s and not k:
            return "Raed Salah", venue, vt
        if k and not s:
            return "Kamal Khatib", venue, vt
    return None, None, None
