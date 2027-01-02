# -*- coding: utf-8 -*-
"""
كشف تحضير — الإصدار الثاني (المبسط) — خاص بالأجانب
====================================================
نسخة مبسطة جداً من برنامج كشف التحضير، للكشف الثاني (الأجانب) فقط:
تحضير شهري بنفس ترتيب الإصدار الأول (من 26 إلى 25، الأسماء بنفس
الترتيب)، ولا شيء غير التحضير: لا أوراق ولا إنذارات ولا إجازات.

- بيانات العمال نفسها: يقرأ ويكتب في kashf_data.json نفسه بجانب
  الملف، في قسم الكشف الثاني فقط، ولا يمس بيانات الإصدار الأول
  (الكشف الأول والأوراق وبوت الإصدار الأول تبقى كما هي).
- له بوت تلقرام خاص به وحده، إعداداته في kashf2_bot.json بجانب
  الملف (توكن بوت جديد من BotFather + كود المشرفين).
- الحفظ تلقائي مع كل ضغطة.

ملاحظة: لا تشغّل الإصدارين معاً في نفس الوقت على نفس البيانات،
حتى لا يكتب أحدهما فوق تعديل الآخر.
"""
import base64
import calendar
import copy
import hashlib
import datetime
import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import threading
import tkinter as tk
import urllib.error
import urllib.request
import webbrowser
from tkinter import filedialog, messagebox, simpledialog, ttk

# أسماء الأجانب (الكشف الثاني) بنفس ترتيب الإصدار الأول تماماً،
# تُستخدم فقط إن لم يوجد ملف البيانات أصلاً.
DEFAULT_NAMES = ['احمد احمد حسن عبده', 'اسامه عبدالله قايد عقيل', 'اصيل محمد شوقي المغوري', 'امجد عبدالله عمر', 'ايمن ناظم عبدالحبيب', 'إسماعيل حسين سوهج هاني', 'إسماعيل عبده ناجي إسماعيل', 'إسماعيل علي حمود إسماعيل', 'بدر محمد حسن سبلل', 'بديع عيظة عوض باحميش', 'بياش', 'حسن نشوان حسن إسماعيل', 'حسين صالح راشد', 'حسين فارس عبده احمد شمسان', 'زيد عبده احمد يحي عمار', 'سراج مياه سلطان احمد', 'سعد صابر  سعد باعياش', 'سعد عبده مارش احمد', 'سعد محمد سعد الوصابي', 'سلطان ماهر عبيد ناصر', 'شومان', 'صالح محمد صالح النهدي', 'صدام عبدالله محمد المخلافي', 'صديق صادق جسار سعيد', 'صلاح عبد علي شريان', 'صلاح محمد عبده  ناجي الكامل', 'عادل يحيى علي يحيى', 'عبد الخالق عبدالله حسين البحري', 'عبدالباسط منصور قائد', 'عبدالقدوس دولال', 'عبدالقوي احمد صالح عبدالقوي', 'عبدالله حسين قائد مردم', 'عبدالله عبدالعزيز علي عمر', 'عبده علي خالد حسن', 'عدنان عمر سالم بن بشر', 'علي عادل علي عادل', 'علي محمد سلمان بلجذم', 'عماد عبده مارش احمد', 'عمرو صالح احمد عمر', 'عواد علي حمدو اسماعيل', 'عيسى عبده مهيوب الحبيشي', 'قصي محمد شوعي المغوري', 'كمال الدين', 'ماجد صالح محمد سعيد', 'مازن عبدالفتاح ثابت الجمل', 'مالك احمد احمد الناصري', 'محمد اريفال اسلام', 'محمد إبراهيم سعد علي', 'محمد حسين حسين محمد', 'محمد راجو مياه', 'محمد رياض محمد ناشر', 'محمد عبدالله محمد خالد', 'محمد فاضل علي احمد', 'محمد مقبل عبدالله محمد', 'محمد ياسر عبدالله مقبل', 'محمود مسعد إبراهيم السيد', 'مد سجون ميا ابوبكار', 'مد مامون حسين حسين', 'مفتاح محمد سنان حمود', 'مكرم حميد محمد العواضي', 'مينت علي', 'نايف عمر المهري', 'نصر سمير الدبعي', 'هشام محسن احمد العواضي', 'يعقوب عبدالله حمود', 'يلياس علي رشيد علي', 'يوسف عبدالله محمد قائد']

STATUSES = ["حاضر", "غائب", "نصف دوام", "تأخير", "سكليف", "إجازة",
            "إجازة أسبوعية"]
SYMBOL = {"حاضر": "✓ حاضر كامل", "غائب": "× غائب",
          "نصف دوام": "½ نصف دوام", "تأخير": "ت تأخير",
          "سكليف": "سكليف", "إجازة": "إجازة",
          "إجازة أسبوعية": "إجازة أسبوعية", "": ""}
# أرقام العمال من 1001 إلى 1100: الأول 1001 والثاني 1002 وهكذا.
EDITION2_VERSION = "3.22"
# صفحة حضور موظفين 2 داخل تلقرام (خدمة Cloudflare مجانية):
# تتحقق من توقيع initData وصلاحية المشرف، والتسجيل يمر
# بمنطق هذا البرنامج نفسه وحفظه المتحقق. لا توكن في الصفحة.
WEBAPP_URL = ("https://uobwbzunqwssjsgrojyb.supabase.co"
              "/functions/v1/mwzfeen2-attendance/")
# الصفحة نفسها على GitHub Pages: Supabase يخدم HTML كنص خام،
# ونداءات الصفحة مطلقة إلى خدمة Supabase أعلاه.
# رقم النسخة في الرابط يكسر تخزين الصفحة في جوال المشرف، فلا
# يفتح نسخة قديمة بعد كل نشر (عيب آيفون 2026-12-30).
WEBAPP_PAGE_URL = ("https://zozoaooc.github.io/mwzfeen2-attendance/"
                   "?v=" + EDITION2_VERSION)
# ألوان مميزة لا تتكرر داخل القائمة، ولا تشبه أصفر نصف الدوام
# ولا برتقالي التأخير حتى لا يلتبس لون المشرف بحالة العامل.
SUPERVISOR_COLORS = ["#86EFAC", "#93C5FD", "#F9A8D4", "#C4B5FD",
                     "#5EEAD4", "#FCA5A5", "#A3E635", "#67E8F9",
                     "#F0ABFC", "#6EE7B7", "#818CF8", "#FDBA74",
                     "#38BDF8", "#BEF264", "#E879F9", "#2DD4BF"]

# قفل كتابة واحد: خيوط البوت/الإشعارات/السحابة لا تكتب الملف
# نفسه في اللحظة نفسها فلا تتصادم على ملف مؤقت واحد في ويندوز.
_FILE_LOCK = threading.RLock()


class SaveError(Exception):
    """فشل حفظ مؤكد: لا يُقال «تم» أبداً بعدها."""


def _atomic_write_json(path, data, indent=None):
    """كتابة ذرية بملف مؤقت فريد + flush + fsync قبل الاستبدال،
    وقراءة تحقق من القرص بعدها. كاتب ثانٍ بملف مؤقت آخر لا
    يتصادم معنا على اسم واحد في ويندوز."""
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=os.path.basename(path) + ".",
                               suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False,
                      separators=None if indent else (",", ":"),
                      indent=indent)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        tmp = None
        try:  # fsync للمجلد حتى يثبت الاستبدال نفسه عند انقطاع كهرباء
            dfd = os.open(directory, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        except Exception:
            pass
        with open(path, encoding="utf-8") as f:
            back = json.load(f)
        if back != data:
            raise SaveError("قراءة التحقق بعد الحفظ لا تطابق المكتوب: %s"
                            % os.path.basename(path))
        return back
    finally:
        if tmp and os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except Exception:
                pass


def _merge3(base, ours, theirs):
    """دمج ثلاثي: تغييرنا على نسخة طازجة كتبها كاتب ثانٍ، فلا
    تُدهس فترة كاملة. ما لم نغيّره يبقى كما كتبه الثاني، وما
    غيّره وحده يبقى، وما غيّرناه وحده يُطبق، والتعارض على نفس
    الخانة لآخر كاتب (نحن) مع بقاء بقية تغييراته."""
    if ours == base:
        return theirs
    if theirs == base or ours == theirs:
        return ours
    if isinstance(base, dict) and isinstance(ours, dict) \
            and isinstance(theirs, dict):
        out = {}
        for key in set(base) | set(ours) | set(theirs):
            if key not in ours:
                if key in theirs and theirs[key] != base.get(key):
                    out[key] = theirs[key]
                continue
            if key not in theirs:
                if ours[key] != base.get(key):
                    out[key] = ours[key]
                continue
            out[key] = _merge3(base.get(key), ours[key], theirs[key])
        return out
    if isinstance(base, list) and isinstance(ours, list) \
            and isinstance(theirs, list) and len(base) == len(ours) \
            and len(theirs) == len(ours):
        return [_merge3(b, o, t) for b, o, t in zip(base, ours, theirs)]
    return ours


def _supervisor_name(source):
    """اسم المشرف وحده من صيغة «البوت — فلان» أو الاسم مجرداً."""
    name = " ".join(str(source or "").split("—")[-1].split())
    if not name or name in ("البوت", "البرنامج", "لوحة الجوال"):
        return ""
    return name


_SUP_COLOR_CACHE = {"stamp": None, "settings": {}}


def supervisor_color(source):
    """لون ثابت مميز لكل مشرف بترتيبه في قائمة المشرفين.
    إعدادات المشرفين تُقرأ مرة وتُخزن مؤقتاً ببصمة الملف،
    فلا قراءة ملف لكل خلية عند رسم كشف 100 عامل."""
    name = _supervisor_name(source)
    if not name:
        return None
    try:
        path = os.path.join(BASE, "kashf2_bot.json")
        stamp = (os.path.getmtime(path), os.path.getsize(path))
        if _SUP_COLOR_CACHE["stamp"] != stamp:
            with open(path, encoding="utf-8") as fh:
                _SUP_COLOR_CACHE["settings"] = json.load(fh)
            _SUP_COLOR_CACHE["stamp"] = stamp
        settings = _SUP_COLOR_CACHE["settings"]
        names = settings.get("names", {})
        for index, chat_id in enumerate(settings.get("supervisors", [])):
            if _supervisor_name(names.get(str(chat_id))) == name:
                return SUPERVISOR_COLORS[index % len(SUPERVISOR_COLORS)]
    except Exception:
        pass
    return SUPERVISOR_COLORS[sum(name.encode("utf-8"))
                              % len(SUPERVISOR_COLORS)]


def supervisor_name_of(emp, day):
    """من يظهر لونه واسمه لعامل في يوم: من حضّره فعلاً أولاً،
    فإن لم يدخل بعد فمن صحّح أو ضبط دوام اليوم/الليلي، حتى
    يظهر لون سعد الوصابي في صف ليلي بلا دخول كما في صف دخوله."""
    day = str(day)
    name = _supervisor_name((emp.get("marked_by") or {}).get(day, ""))
    if name:
        return name
    for item in reversed(corrections_of(emp, day)):
        name = _supervisor_name(item.get("by", ""))
        if name:
            return name
    leave = leave_of(emp, day)
    if leave:
        return _supervisor_name(leave.get("by", ""))
    found = today_exception_of(emp, int(day))
    if found:
        return _supervisor_name(found[1].get("by", ""))
    return ""


def supervisor_color_of(emp, day):
    return supervisor_color(supervisor_name_of(emp, day))


PUNCH_SLOTS = ("in1", "out1", "in2", "out2")


def punch_by_of(emp, day, slot):
    """من سجّل خانة وقت بعينها (دخول1/خروج1/دخول2/خروج2).
    فارغ إن لم يُعرف يقيناً، فلا يُخمَّن من آخر مشرف لليوم."""
    store = (emp or {}).get("punch_by") or {}
    day_store = store.get(str(day)) if isinstance(store, dict) else None
    if isinstance(day_store, dict):
        return str(day_store.get(slot) or "")
    return ""


def punch_edited_of(emp, day, slot):
    """بيانات تعديل خانة وقت {by, reason, at} أو {} إن لم تُعدَّل."""
    store = (emp or {}).get("punch_edited") or {}
    day_store = store.get(str(day)) if isinstance(store, dict) else None
    if isinstance(day_store, dict):
        item = day_store.get(slot)
        if isinstance(item, dict) and (item.get("by")
                                       or item.get("reason")):
            return item
    return {}


def punch_supervisor_name(source):
    """اسم يظهر في مفتاح الألوان: المشرف، أو البرنامج/لوحة الجوال."""
    name = _supervisor_name(source)
    if name:
        return name
    text = str(source or "").strip()
    return text if text in ("البرنامج", "لوحة الجوال") else ""


def punch_slot_color(source):
    """لون خلية الوقت بلون مشرفه؛ البرنامج رمادي فاتح مميز."""
    if punch_supervisor_name(source) in ("البرنامج", "لوحة الجوال"):
        return "#E5E7EB"
    return supervisor_color(source)


def _punch_meta_store(emp, key, day):
    store = emp.get(key)
    if not isinstance(store, dict):
        store = emp[key] = {}
    day_store = store.get(str(day))
    if not isinstance(day_store, dict):
        day_store = store[str(day)] = {}
    return day_store


def set_punch_by(emp, day, slot, source):
    if slot in PUNCH_SLOTS and str(source or "").strip():
        _punch_meta_store(emp, "punch_by", day)[slot] = str(source)


def set_punch_edited(emp, day, slot, by, reason, at=""):
    if slot in PUNCH_SLOTS:
        _punch_meta_store(emp, "punch_edited", day)[slot] = {
            "by": str(by or ""), "reason": str(reason or ""),
            "at": str(at or "")}


def pop_punch_meta(emp, day, slots=PUNCH_SLOTS):
    for key in ("punch_by", "punch_edited"):
        store = emp.get(key)
        if not isinstance(store, dict):
            continue
        day_store = store.get(str(day))
        if isinstance(day_store, dict):
            for slot in slots:
                day_store.pop(slot, None)
            if not day_store:
                store.pop(str(day), None)
        if not store:
            emp.pop(key, None)


UPDATE_SOURCES = [
    "https://raw.githubusercontent.com/zozoaooc/attendance-edition2-updates/main/",
    "https://ghproxy.net/https://raw.githubusercontent.com/zozoaooc/attendance-edition2-updates/main/",
    "https://cdn.statically.io/gh/zozoaooc/attendance-edition2-updates/main/",
    "https://fastly.jsdelivr.net/gh/zozoaooc/attendance-edition2-updates@main/",
    "https://gh-proxy.com/https://raw.githubusercontent.com/zozoaooc/attendance-edition2-updates/main/",
]
NUMBER_BASE = 1001


def emp_number(idx):
    return NUMBER_BASE + idx


STATUS_BG = {"حاضر": "#C6EFCE", "غائب": "#FFC7CE", "نصف دوام": "#DDEBF7",
             "تأخير": "#FFE699", "سكليف": "#FFEB9C", "إجازة": "#BFDBFE",
             "إجازة أسبوعية": "#D9D9D9"}
LEAVE_TYPES = ["سنوية", "بلا راتب", "أخرى"]
LEAVE_BG = "#BFDBFE"


# ---- كتابة الوقت اليدوية بصيغتين معاً في كل مكان (دوام اليوم
# بداية/نهاية، عمل ليلاً، نسيت تحضيره): 24 ساعة مثل 14:00 و22:00،
# أو 12 ساعة مع كلمة صباحاً/ظهراً/عصراً/مغرباً/ليلاً مثل 2 ظهراً
# و10 ليلاً و6:30 مغرباً، والأرقام العربية مقبولة في الصيغتين.
# معنى 12 بوضوح: 12 صباحاً = 00:00 بعد منتصف الليل بداية اليوم،
# و12 ظهراً = 12:00، و12 ليلاً = 24:00 نهاية اليوم إن كانت نهاية
# دوام، و00:00 إن كانت بداية/وقتاً فعلياً. و1-4 ليلاً فجر اليوم
# (01:00-04:00)، و5-11 ليلاً مساءً (17:00-23:00).
# العرض دائماً بالكلمة (2:00 ظهراً) حتى لا يلتبس الوقت.
def parse_day_time(text, allow_24=False):
    """وقت يدوي بصيغتي 24/12 ساعة. يرجع «HH:MM» (و«24:00» نهاية
    فقط إن allow_24) أو None إن كان خاطئاً فيُعاد السؤال."""
    text = str(text or "").strip().translate(str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    text = re.sub(r"[ً-ٰٟـ]", "", text)
    match = re.fullmatch(
        r"(\d{1,2})(?:\s*[:：.٫]\s*(\d{1,2}))?\s*"
        r"(صباحا|فجرا|ظهرا|عصرا|مغربا|مساء|ليلا)?", text)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    suffix = match.group(3)
    if minute > 59:
        return None
    if suffix:
        if not 1 <= hour <= 12:
            return None
        if suffix in ("صباحا", "فجرا"):
            hour %= 12
        elif suffix == "ليلا":
            if hour == 12:
                if minute:
                    hour = 0
                else:
                    return "24:00" if allow_24 else "00:00"
            elif hour > 4:
                hour += 12
        else:  # ظهراً/عصراً/مغرباً/مساءً
            hour = hour % 12 + 12
        return "%02d:%02d" % (hour, minute)
    if hour == 24:
        return "24:00" if allow_24 and not minute else None
    if hour > 23:
        return None
    return "%02d:%02d" % (hour, minute)


def _time_min(text):
    """«HH:MM» (و«24:00») إلى دقائق، أو None."""
    parsed = parse_day_time(text, allow_24=True)
    if not parsed:
        return None
    return int(parsed[:2]) * 60 + int(parsed[3:5])


# ---- استثناء العمل الليلي: عمل بعد 12 ليلاً وانتهى فجراً، يرتاح
# 12 ساعة ويداوم عصراً بنفس الرقم (6 فجراً ← 6 مغرباً) لليوم فقط.
# نموذج البيانات المتفق عليه مع بوت التابلت: داخل سجل العامل في
# sheet2 حقل night_exceptions قاموس بمفتاح رقم اليوم نصاً وقيمته
# {"end": "06:30", "start": "18:30", "by": "اسم المشرف"} 24 ساعة.
def parse_night_end(text):
    """وقت انتهاء العمل الليلي فجراً: «6:30» أو «٦:٣٠» أو
    «6:30 صباحاً». يرجع «HH:MM» أو None إن لم يكن فجراً (0-11)."""
    parsed = parse_day_time(text)
    if not parsed or int(parsed[:2]) > 11:
        return None
    return parsed


def night_start_for(end_text):
    """موعد الدوام بعد راحة 12 ساعة من انتهاء العمل الليلي."""
    return "%02d:%s" % (int(end_text[:2]) + 12, end_text[3:5])


def night_exception_of(emp, day):
    """استثناء العامل الليلي ليوم بعينه أو None إن لم يوجد/لم يصح."""
    if not isinstance(emp, dict):
        return None
    exc = (emp.get("night_exceptions") or {}).get(str(day))
    if not isinstance(exc, dict):
        return None
    end = parse_night_end(exc.get("end", ""))
    if not end:
        return None
    start = exc.get("start") or night_start_for(end)
    if not re.fullmatch(r"\d{2}:\d{2}", str(start)):
        start = night_start_for(end)
    return {"end": end, "start": start, "by": exc.get("by", "")}


def _clock12(time_text):
    return "%d:%s" % (int(time_text[:2]) % 12 or 12, time_text[3:5])


def night_exception_text(exc, with_by=False):
    """«عمل ليلاً حتى 6:30 فجراً، دوامه 6:30 مغرباً»."""
    start_hour = int(exc["start"][:2])
    suffix = ("ظهراً" if start_hour == 12 else
              "مغرباً" if start_hour >= 18 else "عصراً")
    text = ("عمل ليلاً حتى %s فجراً، دوامه %s %s"
            % (_clock12(exc["end"]), _clock12(exc["start"]), suffix))
    by = str(exc.get("by", "") or "").strip()
    if with_by and by and by != "البرنامج":
        text += " — بواسطة المشرف %s" % by
    return text


# ---- «دوام اليوم»: استثناء اليوم فقط، والشفت الأصلي لا يتغير
# لباقي الأيام. نموذج البيانات المتفق عليه مع التابلت: داخل سجل
# العامل day_schedules قاموس بمفتاح رقم اليوم نصاً وقيمته
# {"type": "one"|"two"|"manual", "start": "HH:MM",
#  "end": "HH:MM", "by": "اسم المشرف"} — one: 12:00-24:00،
# two: start 09:00 وend 24:00 مع فترتين ثابتتين
# (9:00 صباحاً–12:00 ظهراً و4:00 عصراً–12:00 ليلاً)،
# manual كما كُتب (ونهاية 24:00 تعني 12 ليلاً).
# اختيار نوع يلغي الآخر: night يمسح day_schedule والعكس.
def day_schedule_of(emp, day):
    """دوام اليوم المختار لعامل في يوم بعينه أو None إن لم يوجد/لم يصح."""
    if not isinstance(emp, dict):
        return None
    raw = (emp.get("day_schedules") or {}).get(str(day))
    if not isinstance(raw, dict):
        return None
    kind = raw.get("type")
    by = raw.get("by", "") or ""
    if kind == "one":
        return {"type": "one", "start": "12:00", "end": "24:00",
                "by": by}
    if kind == "two":
        return {"type": "two", "start": "09:00", "end": "24:00",
                "by": by}
    if kind == "shift":
        try:
            shift_id = int(raw.get("shift"))
            periods = [[int(p[0]), int(p[1])]
                       for p in raw.get("periods") or []]
        except Exception:
            return None
        if not periods:
            return None
        return {"type": "shift", "shift": shift_id,
                "name": str(raw.get("name") or "شفت مخصص"),
                "periods": periods,
                "start": "%02d:%02d" % (periods[0][0] // 60 % 24,
                                        periods[0][0] % 60),
                "end": "%02d:%02d" % (periods[-1][1] // 60 % 24,
                                      periods[-1][1] % 60),
                "by": by}
    if kind == "manual":
        start = parse_day_time(raw.get("start", ""))
        end = parse_day_time(raw.get("end", ""), allow_24=True)
        if not start or not end or _time_min(start) >= _time_min(end):
            return None
        return {"type": "manual", "start": start, "end": end,
                "by": by}
    return None


def day_schedule_text(sched, with_by=False):
    """نص دوام اليوم بالكلمات دائماً حتى لا يلتبس الوقت."""
    if sched["type"] == "one":
        text = ("دوام اليوم: شفت واحد %s–%s"
                % (arabic_clock("12:00"), arabic_clock("24:00")))
    elif sched["type"] == "two":
        text = ("دوام اليوم: شفتان %s–%s و%s–%s"
                % (arabic_clock("09:00"), arabic_clock("12:00"),
                   arabic_clock("16:00"), arabic_clock("24:00")))
    elif sched["type"] == "shift":
        spans = " و".join(
            "%s–%s" % (shift_clock(a), shift_clock(b))
            for a, b in sched["periods"])
        text = "دوام اليوم: %s %s" % (sched["name"], spans)
    else:
        text = ("دوام اليوم: وقت يدوي %s–%s"
                % (arabic_clock(sched["start"]),
                   arabic_clock(sched["end"])))
    by = str(sched.get("by", "") or "").strip()
    if with_by and by and by != "البرنامج":
        text += " — بواسطة المشرف %s" % by
    return text


def day_schedule_short(sched):
    """اسم قصير لدوام اليوم لقوائم التقارير."""
    if sched["type"] == "one":
        return "شفت واحد اليوم"
    if sched["type"] == "two":
        return "شفتان اليوم"
    if sched["type"] == "shift":
        return "%s اليوم" % sched["name"]
    return ("وقت يدوي اليوم %s–%s"
            % (arabic_clock(sched["start"]),
               arabic_clock(sched["end"])))


def today_exception_of(emp, day):
    """استثناء اليوم أياً كان: ("night", exc) أو ("day", sched) أو None."""
    exc = night_exception_of(emp, day)
    if exc:
        return "night", exc
    sched = day_schedule_of(emp, day)
    if sched:
        return "day", sched
    return None


def today_exception_text(emp, day, with_by=False):
    found = today_exception_of(emp, day)
    if not found:
        return ""
    kind, value = found
    if kind == "night":
        return "🌙 " + night_exception_text(value, with_by=with_by)
    return day_schedule_text(value, with_by=with_by)


# ---- غياب شفت واحد من الشفتين (الغياب الجماعي فقط) ----
# نموذج البيانات المتفق عليه مع بوت التابلت: داخل سجل العامل في
# sheet2 حقل shift_absences قاموس بمفتاح رقم اليوم نصاً وقيمته
# {"morning": {"by": "اسم المشرف", "time": "HH:MM"},
#  "evening": {...}} — غياب صباحي فقط لا يمنع دخول العصرية،
# وغياب مسائي بعد حضور الصباح يبقى نصف دوام، والشفتان معاً غائب.
def shift_absences_of(emp, day):
    if not isinstance(emp, dict):
        return {}
    raw = (emp.get("shift_absences") or {}).get(str(day))
    if not isinstance(raw, dict):
        return {}
    out = {}
    for which in ("morning", "evening"):
        item = raw.get(which)
        if isinstance(item, dict):
            out[which] = {"by": item.get("by", "") or "",
                          "time": item.get("time", "") or ""}
        elif item:
            out[which] = {"by": "", "time": ""}
    return out


def shift_absence_text(emp, day, with_by=False):
    absences = shift_absences_of(emp, day)
    if not absences:
        return ""
    if len(absences) == 2:
        text = "غياب الشفتين الصباحي والمسائي"
    elif "morning" in absences:
        text = "غياب الشفت الصباحي"
    else:
        text = "غياب الشفت المسائي"
    if with_by:
        bys = []
        for which in ("morning", "evening"):
            by = (absences.get(which) or {}).get("by", "").strip()
            if by and by not in bys:
                bys.append(by)
        if bys:
            text += " — بواسطة المشرف %s" % "، ".join(bys)
    return text


# ---- «نسيت تحضيره»: تصحيح دخول/خروج منسي بوقته الفعلي ----
# نموذج البيانات المتفق عليه مع بوت التابلت: داخل سجل العامل في
# sheet2 حقل corrections قاموس بمفتاح رقم اليوم نصاً، قيمته قائمة
# عناصر {"kind": "in"|"out", "actual": "HH:MM",
# "corrected_at": "HH:MM", "by": "اسم المشرف", "reason": "..."}
# ويدخل مزامنة السحابة مع بيانات العامل في kashf_data.json،
# وتوكن البوت لا يدخلها أبداً.
def parse_clock_time(text):
    """وقت فعلي يدوي بصيغتي 24/12 ساعة: «9:05» أو «٩:٠٥» أو
    «18:10» أو «6:10 مغرباً». يرجع «HH:MM» أو None إن كان خاطئاً.
    «12 ليلاً» هنا 00:00 و«12 صباحاً» 00:00 أيضاً."""
    return parse_day_time(text)


def arabic_clock(time_text):
    """«09:05» ← «9:05 صباحاً»، «18:10» ← «6:10 مغرباً»،
    «24:00» ← «12:00 ليلاً»، «00:00» ← «12:00 صباحاً»."""
    if str(time_text).strip() == "24:00":
        return "12:00 ليلاً"
    parsed = parse_clock_time(time_text)
    if not parsed:
        return str(time_text)
    hour = int(parsed[:2])
    if hour == 0 and parsed[3:5] == "00":
        return "12:00 صباحاً"
    if 5 <= hour < 12:
        suffix = "صباحاً"
    elif 12 <= hour <= 14:
        suffix = "ظهراً"
    elif 15 <= hour < 18:
        suffix = "عصراً"
    elif 18 <= hour < 20:
        suffix = "مغرباً"
    else:
        suffix = "ليلاً"
    return "%d:%s %s" % (hour % 12 or 12, parsed[3:5], suffix)


def shift_clock(minutes):
    """وقت شفت بالدقائق بالكلمة: منتصف الليل «12:00 ليلاً» دائماً
    لا «صباحاً» (3.21)، وما بعدها لليوم التالي بوقته الفعلي."""
    minutes = int(minutes)
    if minutes % 1440 == 0:
        return "12:00 ليلاً"
    return arabic_clock("%02d:%02d" % (minutes // 60 % 24,
                                       minutes % 60))


def corrections_of(emp, day):
    """تصحيحات «نسيت تحضيره» لعامل في يوم بعينه (قائمة سليمة فقط)."""
    if not isinstance(emp, dict):
        return []
    items = (emp.get("corrections") or {}).get(str(day))
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)
            and item.get("kind") in ("in", "out")
            and parse_clock_time(item.get("actual", ""))]


def correction_text(number, name, item):
    """«صُحح دخول 1030 — كمال، الوقت الفعلي 9:05 صباحاً، صُحح
    الساعة 6:10 مغرباً بواسطة المشرف فلان، السبب: نسيان المشرف»."""
    by = str(item.get("by", "") or "").strip()
    who = ("بواسطة البرنامج" if by in ("", "البرنامج")
           else "بواسطة المشرف %s" % by)
    return ("صُحح %s %s — %s، الوقت الفعلي %s، صُحح الساعة %s %s، "
            "السبب: %s"
            % ("دخول" if item.get("kind") == "in" else "خروج",
               number, name, arabic_clock(item.get("actual", "")),
               arabic_clock(item.get("corrected_at", "")), who,
               item.get("reason", "") or "—"))


# ---- المخالفات والإنذارات والخصميات ----
# نموذج البيانات المتفق عليه مع التابلت: داخل سجل العامل في sheet2
# حقل violations قائمة سجلات {"id","date","day","kind","amount",
# "note","by","time"} وkind: violation|warning|deduction.
# الملاحظة إلزامية لكل خيار، والمبلغ للخصم فقط. تدخل مزامنة
# السحابة مع بيانات العامل، وتوكن البوت لا يدخلها أبداً.
VIOLATION_KINDS = {"violation": "مخالفة", "warning": "إنذار",
                   "deduction": "خصم"}
VIOLATION_BUTTONS = {"⚠️ مخالفة": "violation",
                     "📄 إنذار": "warning",
                     "💸 خصم بمبلغ": "deduction"}


def parse_amount(text):
    """مبلغ خصم: «150» أو «١٥٠» أو «150.5» يرجع عدداً أو None."""
    text = str(text or "").strip().translate(str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    text = text.replace("ريال", "").replace(",", "").strip()
    if not re.fullmatch(r"\d+(\.\d{1,2})?", text):
        return None
    value = float(text)
    if value <= 0 or value > 1000000:
        return None
    return int(value) if value == int(value) else value


def amount_text(value):
    value = float(value or 0)
    return ("%d" % value) if value == int(value) else ("%.2f" % value)


def violations_of(emp, day=None):
    """سجلات مخالفات العامل السليمة، أو ليوم بعينه إن حُدد."""
    if not isinstance(emp, dict):
        return []
    items = emp.get("violations")
    if not isinstance(items, list):
        return []
    out = []
    for item in items:
        if not isinstance(item, dict):
            continue
        if item.get("kind") not in VIOLATION_KINDS:
            continue
        if not str(item.get("note", "") or "").strip():
            continue
        if day is not None and int(item.get("day") or 0) != int(day):
            continue
        out.append(item)
    return out


def violation_count(emp):
    return sum(1 for v in violations_of(emp)
               if v.get("kind") in ("violation", "warning"))


def deduction_total(emp):
    return sum(float(v.get("amount") or 0)
               for v in violations_of(emp)
               if v.get("kind") == "deduction")


def violation_text(number, name, item):
    """«1024 محمد — مخالفة: تأخير متكرر — 29/12/2026 — المشرف بديع»."""
    kind = VIOLATION_KINDS.get(item.get("kind"), "مخالفة")
    date = parse_leave_date(item.get("date", ""))
    when = ("%d/%d/%d" % (date.day, date.month, date.year)
            if date else str(item.get("date", "")))
    head = "%s %s — %s" % (number, name, kind)
    if item.get("kind") == "deduction":
        head += " %s ريال" % amount_text(item.get("amount"))
    by = str(item.get("by", "") or "").strip()
    who = ("البرنامج" if by in ("", "البرنامج")
           else "المشرف %s" % by)
    return "%s: %s — %s — %s" % (
        head, str(item.get("note", "")).strip(), when, who)


# ---- «إجازة»: تضغط على العامل وتختار إجازة من لوحة التحكم ----
# نموذج البيانات المتفق عليه مع التابلت: داخل سجل العامل في
# sheet2 حقل leaves قائمة سجلات {"from": "YYYY-MM-DD",
# "to": "YYYY-MM-DD", "type": "سنوية"|"بلا راتب"|"أخرى",
# "by": "...", "cancelled": ["YYYY-MM-DD"],
# "ended_early": "YYYY-MM-DD"} وحقل leave_days قاموس بمفتاح
# رقم اليوم نصاً لهذه الفترة {from,to,type,by} للأيام المشمولة
# غير الملغاة، وحالتها في days هي «إجازة» بلون #BFDBFE.
# تُحفظ مع بيانات العامل في kashf_data.json فتدخل مزامنة
# السحابة، وتوكن البوت لا يدخلها أبداً.
def parse_leave_date(text):
    """تاريخ إجازة يدوي: «2026-12-28» أو «28/12/2026» أو
    «28-12-2026» أو «28/12» (سنة اليوم)، أرقام عربية مقبولة.
    يرجع datetime.date أو None إن كان خاطئاً."""
    text = str(text or "").strip().translate(str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    match = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", text)
    if match:
        year, month, day = (int(match.group(1)), int(match.group(2)),
                            int(match.group(3)))
    else:
        match = re.fullmatch(
            r"(\d{1,2})[-/](\d{1,2})(?:[-/](\d{2,4}))?", text)
        if not match:
            return None
        day, month = int(match.group(1)), int(match.group(2))
        year = int(match.group(3)) if match.group(3) else \
            datetime.date.today().year
        if year < 100:
            year += 2000
    try:
        return datetime.date(year, month, day)
    except ValueError:
        return None


def leave_records(emp):
    """سجلات إجازة العامل السليمة فقط."""
    if not isinstance(emp, dict):
        return []
    records = emp.get("leaves")
    if not isinstance(records, list):
        return []
    out = []
    for record in records:
        if not isinstance(record, dict):
            continue
        start = parse_leave_date(record.get("from", ""))
        end = parse_leave_date(record.get("to", ""))
        if not start or not end or end < start:
            continue
        cancelled = record.get("cancelled")
        out.append({
            "from": start.isoformat(), "to": end.isoformat(),
            "type": record.get("type") if record.get("type")
            in LEAVE_TYPES else "أخرى",
            "by": record.get("by", "") or "",
            "cancelled": [str(c) for c in cancelled]
            if isinstance(cancelled, list) else [],
            **({"ended_early": record["ended_early"]}
               if record.get("ended_early") else {})})
    return out


def leave_of(emp, day):
    """إجازة العامل في يوم من هذه الفترة أو None."""
    if not isinstance(emp, dict):
        return None
    leave = (emp.get("leave_days") or {}).get(str(day))
    return leave if isinstance(leave, dict) and leave.get("from") \
        else None


def leave_text(record, with_by=False):
    """«إجازة سنوية من 28/12/2026 إلى 5/1/2027»."""
    start = parse_leave_date(record.get("from", ""))
    end = parse_leave_date(record.get("to", ""))
    if not start or not end:
        return "إجازة"
    text = ("إجازة %s من %d/%d/%d إلى %d/%d/%d"
            % (record.get("type", "أخرى"), start.day, start.month,
               start.year, end.day, end.month, end.year))
    by = str(record.get("by", "") or "").strip()
    if with_by and by and by != "البرنامج":
        text += " — بواسطة المشرف %s" % by
    return text


def period_date(year, month, day):
    """تاريخ يوم من فترة كشف (26 من شهر الفترة إلى 25 من التالي)."""
    if day >= 26:
        return datetime.date(year, month, day)
    month += 1
    if month > 12:
        month, year = 1, year + 1
    return datetime.date(year, month, day)


def script_dir():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return os.getcwd()


BASE = script_dir()
DATA_FILE = os.path.join(script_dir(), "kashf_data.json")
BOT_FILE = os.path.join(script_dir(), "kashf2_bot.json")
SETTLED_FILE = os.path.join(script_dir(), "kashf2_settled.json")
REMOVED_FILE = os.path.join(script_dir(), "kashf2_removed.json")
SHIFTS_FILE = os.path.join(script_dir(), "kashf2_shifts.json")
LOG_FILE = os.path.join(script_dir(), "kashf2_log.json")


def period_days(year, month):
    last = calendar.monthrange(year, month)[1]
    return list(range(26, last + 1)) + list(range(1, 26))


def period_key(year, month):
    return "%d-%02d" % (year, month)


def today_period():
    t = datetime.date.today()
    if t.day >= 26:
        return t.year, t.month
    if t.month == 1:
        return t.year - 1, 12
    return t.year, t.month - 1


def normalize(text):
    text = (text or "").strip()
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"),
                 ("ى", "ي"), ("ئ", "ي"), ("ؤ", "و")):
        text = text.replace(a, b)
    text = re.sub(r"[ً-ٰٟـ]", "", text)
    return re.sub(r"\s+", " ", text)


def find_matches(query, employees):
    """أسماء تطابق البحث: الاسم الأول أولاً ثم أي جزء من الاسم."""
    q = normalize(query)
    if not q:
        return []
    named = [e for e in employees if e.get("name", "").strip()]
    first = [e for e in named
             if normalize(e["name"]).split(" ")[0].startswith(q)]
    if first:
        return first
    return [e for e in named if q in normalize(e["name"])]


class CloudError(Exception):
    pass


class OfflineError(CloudError):
    """لا اتصال: العملية قابلة للحفظ محلياً والرفع لاحقاً."""


class ConflictError(CloudError):
    """النسخة السحابية أحدث من المتوقعة: لم يُكتب شيء فوقها."""

    def __init__(self, message, backup_path=None, remote=None):
        super().__init__(message)
        self.backup_path = backup_path
        self.remote = remote


def _urllib_transport(method, url, headers, body):
    req = urllib.request.Request(url, method=method, headers=headers,
                                 data=body)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        try:
            return exc.code, json.loads(raw) if raw else None
        except ValueError:
            return exc.code, {"message": raw}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise OfflineError(str(exc))


class CloudSync:
    def __init__(self, base_url, anon_key, transport=None,
                 backup_dir=".", state_id="main"):
        self.base_url = base_url.rstrip("/")
        self.anon_key = anon_key
        self.transport = transport or _urllib_transport
        self.backup_dir = backup_dir
        self.state_id = state_id
        self.access_token = None  # في الذاكرة فقط

    def _headers(self, auth=True):
        headers = {"apikey": self.anon_key,
                   "Content-Type": "application/json"}
        if auth and self.access_token:
            headers["Authorization"] = "Bearer " + self.access_token
        return headers

    def login(self, email, password):
        """تسجيل دخول Supabase Auth. كلمة المرور لا تُحفظ في أي مكان."""
        body = json.dumps({"email": email, "password": password}).encode()
        status, payload = self.transport(
            "POST", self.base_url + "/auth/v1/token?grant_type=password",
            self._headers(auth=False), body)
        if status != 200 or not payload or not payload.get("access_token"):
            raise CloudError("فشل تسجيل الدخول (%s)" % status)
        self.access_token = payload["access_token"]
        return payload.get("user", {})

    def pull(self):
        """يرجع {'data','version','updated_at','updated_by'} أو None إن لا صف."""
        url = (self.base_url + "/rest/v1/kashf_state?id=eq." + self.state_id
               + "&select=data,version,updated_at,updated_by")
        status, payload = self.transport("GET", url, self._headers(), None)
        if status != 200:
            raise CloudError("فشل السحب (%s)" % status)
        return payload[0] if payload else None

    def _backup(self, data, expected_version):
        os.makedirs(self.backup_dir, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        path = os.path.join(
            self.backup_dir, "kashf_conflict_backup_%s.json" % stamp)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"expected_version": expected_version, "data": data},
                      f, ensure_ascii=False, indent=1)
        return path

    def push(self, data, expected_version, updated_by=""):
        """دفع مشروط بالنسخة. يرجع رقم النسخة الجديدة.

        expected_version=0 يعني أول رفع (إنشاء الصف).
        عند التعارض: نسخة احتياطية محلية + ConflictError، ولا كتابة فوق الأحدث.
        """
        if expected_version == 0:
            headers = self._headers()
            headers["Prefer"] = "return=representation"
            body = json.dumps([{"id": self.state_id, "data": data,
                                "version": 1,
                                "updated_by": updated_by}]).encode()
            status, payload = self.transport(
                "POST", self.base_url + "/rest/v1/kashf_state",
                headers, body)
            if status in (200, 201) and payload:
                return payload[0]["version"]
            if status == 409:
                raise ConflictError(
                    "الصف موجود أصلاً بنسخة أحدث",
                    backup_path=self._backup(data, expected_version),
                    remote=self.pull())
            raise CloudError("فشل أول رفع (%s)" % status)
        body = json.dumps({
            "p_id": self.state_id, "p_data": data,
            "p_expected_version": expected_version,
            "p_updated_by": updated_by}).encode()
        status, payload = self.transport(
            "POST", self.base_url + "/rest/v1/rpc/update_kashf_state",
            self._headers(), body)
        if status != 200:
            raise CloudError("فشل الدفع (%s)" % status)
        if not payload:  # صفر صفوف = النسخة تغيّرت من جهاز آخر
            raise ConflictError(
                "تعارض نسخ: السحابة أحدث، لم يُدهس شيء",
                backup_path=self._backup(data, expected_version),
                remote=self.pull())
        return payload[0]["version"]


class PendingQueue:
    """حفظ عملية دفع واحدة محلياً عند انقطاع النت، ورفعها عند عودته."""

    def __init__(self, path):
        self.path = path

    def save(self, data, expected_version, updated_by=""):
        _atomic_write_json(self.path, {
            "data": data, "expected_version": expected_version,
            "updated_by": updated_by})

    def load(self):
        if not os.path.exists(self.path):
            return None
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def clear(self):
        if os.path.exists(self.path):
            os.remove(self.path)

    def push_or_queue(self, sync, data, expected_version, updated_by=""):
        """يرجع رقم النسخة، أو None إن حُفظت للرفع لاحقاً."""
        try:
            version = sync.push(data, expected_version, updated_by)
        except OfflineError:
            self.save(data, expected_version, updated_by)
            return None
        self.clear()
        return version

    def flush(self, sync):
        """رفع المعلّق. يرجع رقم النسخة أو None إن لا معلّق/لا نت.
        التعارض يمر كما هو (ConflictError) ولا يُحذف المعلّق."""
        pending = self.load()
        if not pending:
            return None
        try:
            version = sync.push(pending["data"],
                                pending["expected_version"],
                                pending.get("updated_by", ""))
        except OfflineError:
            return None
        self.clear()
        return version


CLOUD_URL = "https://uobwbzunqwssjsgrojyb.supabase.co"
CLOUD_FILE = os.path.join(script_dir(), "kashf2_cloud.json")
CLOUD_PENDING_FILE = os.path.join(script_dir(), "kashf2_cloud_pending.json")
# ملفات حالة الإصدار الثاني المزامنة — لا يُرفع kashf2_bot.json أبداً
# (فيه توكن البوت وكود المشرفين)، ولا إعدادات السحابة ولا المعلّق.
CLOUD_SYNC_FILES = ["kashf2_settled.json", "kashf2_removed.json",
                    "kashf2_shifts.json", "kashf2_log.json",
                    "kashf2_roster_sync.json"]


def cloud_collect(base_dir=None):
    """حزمة المزامنة من القرص: بيانات الكشف + ملفات الحالة، بلا توكن."""
    base_dir = base_dir or script_dir()
    payload = {"kashf_data": {}, "files": {}}
    path = os.path.join(base_dir, "kashf_data.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            payload["kashf_data"] = json.load(f)
    for name in CLOUD_SYNC_FILES:
        path = os.path.join(base_dir, name)
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    payload["files"][name] = json.load(f)
            except Exception:
                pass
    return payload


def cloud_backup_local(base_dir=None):
    """نسخة احتياطية بتاريخها من كل ملفات المزامنة قبل أي استبدال."""
    base_dir = base_dir or script_dir()
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    dest = os.path.join(base_dir, "cloud_backups", stamp)
    os.makedirs(dest, exist_ok=True)
    for name in ["kashf_data.json"] + CLOUD_SYNC_FILES:
        src = os.path.join(base_dir, name)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(dest, name))
    return dest


def cloud_apply(payload, base_dir=None):
    """استبدال المحلي بالسحابي بعد نسخة احتياطية. يرجع مسارها.
    لا يمس kashf2_bot.json ولا إعدادات السحابة أبداً."""
    if not isinstance(payload, dict) or not isinstance(
            payload.get("kashf_data"), dict) or "sheets" not in payload["kashf_data"]:
        raise CloudError("بيانات السحابة غير سليمة، لم يُستبدل شيء")
    base_dir = base_dir or script_dir()
    backup = cloud_backup_local(base_dir)
    def write(name, value):
        _atomic_write_json(os.path.join(base_dir, name), value, indent=2)
    write("kashf_data.json", payload["kashf_data"])
    for name, value in (payload.get("files") or {}).items():
        if name in CLOUD_SYNC_FILES:  # قائمة بيضاء صارمة
            write(name, value)
    return backup



class _BatchContext:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        self.data.begin_batch()
        return self.data

    def __exit__(self, exc_type, exc, tb):
        # حتى عند خطأ داخل الدفعة: يُحفظ ما تم أو يرتفع الخطأ،
        # ولا يبقى Batch عالقاً يجعل الحفظ المفرد صامتاً
        self.data.end_batch()
        return False


class _PeriodContext:
    def __init__(self, data, date):
        self.data = data
        self.date = date

    def __enter__(self):
        data = self.data
        target = Data._period_of_date(self.date)
        data._period_ctx.append(
            (data.year, data.month, data.employees,
             data._baseline_employees, data._baseline_key))
        if target != (data.year, data.month):
            data.refresh_if_changed()
            fresh, fp = data._read_fresh()
            data._file_cache = fresh
            data._file_stamp = data._stamp(DATA_FILE)
            data._loaded_fingerprint = fp
            sheet2 = data._sheet2(fresh)
            data._ensure_period_in(sheet2, target[0], target[1])
            data.year, data.month = target
            data.employees = sheet2["periods"][
                period_key(target[0], target[1])]["employees"]
            data.apply_shifts()
            data._set_baseline()
        else:
            data.refresh_if_changed()
        return data

    def __exit__(self, exc_type, exc, tb):
        data = self.data
        year, month, employees, baseline, key = data._period_ctx.pop()
        if (year, month) != (data.year, data.month):
            data.year, data.month = year, month
            # المعروضة تُقرأ طازجة إن تغيرت أثناء السياق
            stamp = data._stamp(DATA_FILE)
            if stamp != data._file_stamp or \
                    employees != baseline:
                data.employees = employees
                data._baseline_employees = baseline
                data._baseline_key = key
                if employees == baseline:
                    data._file_stamp = None
                    data.refresh_if_changed()
            else:
                data.employees = employees
                data._baseline_employees = baseline
                data._baseline_key = key
        return False


class Data:
    """بيانات الأجانب من ملف الإصدار الأول نفسه، قسم الكشف الثاني فقط."""

    def __init__(self):
        self.year, self.month = today_period()
        self.employees = []
        self.on_save = None  # دفع سحابي تلقائي بعد الحفظ إن سُجل الدخول
        # تخزين مؤقت ببصمة الملف: لا إعادة قراءة وتحليل لملف
        # البيانات/السجل/الشفتات مع كل عامل وكل ضغطة
        self._file_cache = None
        self._file_stamp = None
        self._log_cache = None
        self._log_stamp = None
        self._shifts_cache = None
        self._shifts_stamp = None
        self._batch_depth = 0
        self._batch_dirty = False
        self._batch_log_dirty = False
        self._last_backup = 0
        # بصمة ما حُمّل ونسخته الأساسية لدمج كاتب ثانٍ بدل دهسه
        self._loaded_fingerprint = None
        self._baseline_employees = None
        self._baseline_key = None
        self._log_baseline = None
        self._shifts_baseline = None
        # آخر نسخة سليمة من قسم الأجانب في الذاكرة: حارس ضد كتابة
        # خارجية ممسوحة (إصدار أول بذاكرة قديمة حفظ فأسقط أوقاتنا)
        self._good_sheet2 = None
        self._good_extra_count = 0
        self._period_ctx = []
        self.load()

    @staticmethod
    def _stamp(path):
        try:
            st = os.stat(path)
            return (st.st_mtime_ns, st.st_size)
        except Exception:
            return None

    @staticmethod
    def _fingerprint(path):
        try:
            with open(path, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()
        except Exception:
            return None

    def _read_fresh(self, path=DATA_FILE):
        """قراءة من القرص متجاوزة الكاش تماماً (للتحقق والدمج)."""
        if not os.path.exists(path):
            return {}, None
        with open(path, "rb") as f:
            raw = f.read()
        return json.loads(raw.decode("utf-8")), \
            hashlib.sha256(raw).hexdigest()

    _EXTRA_KEYS = ("times", "punches", "marked_by", "punch_by",
                   "punch_edited", "exit_reason_by", "night_exceptions",
                   "day_schedules", "corrections", "exit_reasons",
                   "leaves", "leave_days", "shift_absences", "violations", "notes")

    @classmethod
    def _extra_count(cls, sheet2):
        total = 0
        for period in (sheet2 or {}).get("periods", {}).values():
            for emp in period.get("employees", []):
                for key in cls._EXTRA_KEYS:
                    value = emp.get(key)
                    if isinstance(value, dict):
                        total += sum(1 for v in value.values() if v)
                    elif value:
                        total += 1
        return total

    def _remember_good(self, data):
        try:
            sheet2 = self._sheet2(data)
            self._good_sheet2 = copy.deepcopy(sheet2)
            self._good_extra_count = self._extra_count(sheet2)
        except Exception:
            pass

    def _guard_wipe(self, fresh):
        """كتابة خارجية أسقطت مفاتيح الإصدار الثاني جماعياً؟
        يرجع (البيانات، هل استُعيدت). الاستعادة: قسم الأجانب من
        آخر نسخة سليمة في الذاكرة، وبقية الملف كما كتبه الخارجي
        (تعديلات الكشف الأول لا تضيع)."""
        if not self._good_sheet2 or self._good_extra_count < 10:
            return fresh, False
        try:
            fresh_count = self._extra_count(self._sheet2(fresh))
        except Exception:
            return fresh, False
        loss = self._good_extra_count - fresh_count
        if loss < 10 or fresh_count >= self._good_extra_count * 0.85:
            return fresh, False
        restored = copy.deepcopy(fresh)
        restored.setdefault("sheets", {})["sheet2"] = \
            copy.deepcopy(self._good_sheet2)
        return restored, True

    def _restore_wiped(self, fresh):
        """استعادة ملف ممسوح على القرص وتسجيلها. يرجع البيانات."""
        restored, wiped = self._guard_wipe(fresh)
        if not wiped:
            return fresh, False
        _atomic_write_json(DATA_FILE, restored)
        self._file_cache = restored
        self._file_stamp = self._stamp(DATA_FILE)
        self._loaded_fingerprint = self._fingerprint(DATA_FILE)
        try:
            self.log("رُفضت كتابة خارجية ممسوحة أسقطت أوقات "
                     "الإصدار الثاني، واستُعيدت بيانات الأجانب "
                     "من آخر نسخة سليمة في الذاكرة")
        except Exception:
            pass
        return restored, True

    def _read_file(self):
        stamp = self._stamp(DATA_FILE)
        if stamp is None:
            return {}
        if self._file_cache is not None and stamp == self._file_stamp:
            return self._file_cache
        data, fp = self._read_fresh()
        if self._file_cache is not None and self._good_sheet2:
            data, wiped = self._restore_wiped(data)
            if wiped:
                return data
        self._file_cache, self._file_stamp = data, stamp
        if self._loaded_fingerprint is None:
            self._loaded_fingerprint = fp
        return data

    def _set_baseline(self):
        self._baseline_employees = copy.deepcopy(self.employees)
        self._baseline_key = period_key(self.year, self.month)

    def refresh_if_changed(self):
        """كاتب ثانٍ غيّر الملف ولا تعديل محلي غير محفوظ: اعتمد
        نسخته للفترة المعروضة حتى لا تعمل اللوحة على نسخة قديمة."""
        if self._batch_depth or self._batch_dirty:
            return False
        stamp = self._stamp(DATA_FILE)
        if stamp is None or stamp == self._file_stamp:
            return False
        if self._baseline_employees is not None and \
                self.employees != self._baseline_employees:
            return False  # عندنا غير محفوظ: الدمج عند الحفظ يحسم
        data, fp = self._read_fresh()
        data, wiped = self._restore_wiped(data)
        if not wiped:
            self._file_cache, self._file_stamp = data, stamp
            self._loaded_fingerprint = fp
            self._remember_good(data)
        sheet2 = self._sheet2(data)
        self._ensure_period(sheet2)
        self.employees = sheet2["periods"][
            period_key(self.year, self.month)]["employees"]
        self.apply_shifts()
        self._set_baseline()
        return True

    def period_context(self, date):
        """سياق فترة تاريخ الرسالة لا الفترة المعروضة: دخول 27/12
        يُسجل في فترة 27/12 ولو اللوحة على شهر آخر، ثم تعود
        اللوحة لعرضها كما كانت. قابل للتداخل."""
        return _PeriodContext(self, date)

    def begin_batch(self):
        """عملية جماعية: الحفظ والسجل مرة واحدة في النهاية،
        لا كتابة ملف كامل لكل عامل من المئة."""
        self._batch_depth += 1

    def end_batch(self):
        # البيانات أولاً ثم السجل، وأعلام الاتساخ لا تُمسح إلا
        # بعد نجاح الكتابة وقراءة التحقق؛ الفشل يبقيها ويرفع
        # SaveError فلا «تم» كاذب ولا حفظ مفرد صامت بعده
        try:
            if self._batch_depth > 1:
                return
            if self._batch_dirty:
                last = None
                for _attempt in range(3):
                    try:
                        with _FILE_LOCK:
                            self._save_locked()
                        last = None
                        break
                    except Exception as exc:
                        last = exc
                        time.sleep(0.05)
                if last is not None:
                    raise SaveError("لم يُحفظ ملف البيانات: %s" % last)
                self._batch_dirty = False
            if self._batch_log_dirty:
                self._write_log()
                self._batch_log_dirty = False
        finally:
            self._batch_depth = max(0, self._batch_depth - 1)

    def batch(self):
        return _BatchContext(self)

    def _sheet2(self, data):
        sheets = data.setdefault("sheets", {})
        return sheets.setdefault("sheet2", {"current_period": None, "periods": {}})

    def _roster(self, sheet2):
        periods = sheet2.get("periods", {})
        if periods:
            latest = periods[sorted(periods)[-1]]
            return [{"name": e.get("name", ""), "off": e.get("off", ""),
                     "section": e.get("section", "الرجال"), "days": {},
                     "shifts": e.get("shifts", 1),
                     "leaves": json.loads(json.dumps(
                         leave_records(e)))}
                    for e in latest.get("employees", [])]
        return ([{"name": n, "off": "", "section": "الرجال", "days": {}}
                 for n in DEFAULT_NAMES]
                + [{"name": "", "off": "", "section": "الرجال", "days": {}}
                   for _ in range(6)])

    def reset_shifts_once(self):
        mapping = self.shifts_map()
        if mapping.get("_reset_2026_12_25"):
            return
        _atomic_write_json(SHIFTS_FILE, {"_reset_2026_12_25": 1})
        self._shifts_cache = {"_reset_2026_12_25": 1}
        self._shifts_stamp = self._stamp(SHIFTS_FILE)
        self._shifts_baseline = copy.deepcopy(self._shifts_cache)
        for emp in self.employees:
            emp["shifts"] = 1
        self.log("تصفير شفتات كل العمال بأمر المدير")

    def shifts_map(self):
        stamp = self._stamp(SHIFTS_FILE)
        if stamp is None:
            return {}
        if self._shifts_cache is not None and \
                stamp == self._shifts_stamp:
            return self._shifts_cache
        try:
            with open(SHIFTS_FILE, encoding="utf-8") as f:
                mapping = json.load(f)
        except Exception:
            return {}
        self._shifts_cache, self._shifts_stamp = mapping, stamp
        if self._shifts_baseline is None:
            self._shifts_baseline = copy.deepcopy(mapping)
        return mapping

    def _save_shifts_map(self, mapping):
        with _FILE_LOCK:
            last = None
            for _attempt in range(3):
                try:
                    fresh, _fp = self._read_fresh(SHIFTS_FILE)
                    if not isinstance(fresh, dict):
                        fresh = {}
                    merged = _merge3(self._shifts_baseline or {},
                                     mapping, fresh)
                    _atomic_write_json(SHIFTS_FILE, merged)
                    self._shifts_cache = merged
                    self._shifts_stamp = self._stamp(SHIFTS_FILE)
                    self._shifts_baseline = copy.deepcopy(merged)
                    # من يقرأ mapping بعد الحفظ يرى المدموج
                    if merged is not mapping:
                        mapping.clear()
                        mapping.update(copy.deepcopy(merged))
                    return
                except Exception as exc:
                    last = exc
                    time.sleep(0.05)
            raise SaveError("لم يُحفظ ملف الشفتات: %s" % last)


    # ---- سجل الشفتات (3.20): القياسيان كما هما، ومخصصة يضيفها
    # المالك/المشرفون بلا حد لعددها، في ملف الشفتات نفسه تحت
    # _custom_shifts حتى تنتقل بالمزامنة ولا تضيع بأي حفظ آخر.
    # قيمة شفت العامل رقم: 1 شفت واحد، 2 شفتان، 3 فأعلى مخصص.
    BUILTIN_SHIFTS = {
        1: {"name": "شفت واحد", "periods": [[720, 1440]]},
        2: {"name": "شفتان", "periods": [[540, 720], [960, 1440]]},
    }

    def custom_shifts(self):
        raw = self.shifts_map().get("_custom_shifts")
        return raw if isinstance(raw, dict) else {}

    def shift_def(self, value):
        """تعريف شفت برقمه {id,name,periods,archived,by} أو None.
        المؤرشف يبقى معروفاً لتاريخ عماله وإن خفي من الاختيارات."""
        try:
            value = int(value)
        except (TypeError, ValueError):
            return None
        if value in self.BUILTIN_SHIFTS:
            base = self.BUILTIN_SHIFTS[value]
            return {"id": value, "name": base["name"],
                    "periods": [list(p) for p in base["periods"]],
                    "archived": False, "by": "", "builtin": True}
        rec = self.custom_shifts().get(str(value))
        if not isinstance(rec, dict) or not rec.get("name"):
            return None
        periods = []
        for p in rec.get("periods") or []:
            try:
                periods.append([int(p[0]), int(p[1])])
            except Exception:
                return None
        if not periods:
            return None
        return {"id": value, "name": str(rec["name"]),
                "periods": periods,
                "archived": bool(rec.get("archived")),
                "by": rec.get("by", "") or "", "builtin": False}

    def valid_shift(self, value, allow_archived=True):
        d = self.shift_def(value)
        return bool(d and (allow_archived or not d["archived"]))

    def shift_defs(self, include_archived=False):
        """كل الشفتات مرتبة ببداية أول فترة ثم الاسم، بلا حد
        لعددها؛ كل قائمة ومجموعة وزر يتولد منها ديناميكياً."""
        out = [self.shift_def(1), self.shift_def(2)]
        for key in self.custom_shifts():
            d = self.shift_def(key)
            if d and (include_archived or not d["archived"]):
                out.append(d)
        out.sort(key=lambda d: (d["periods"][0][0], d["name"],
                                d["id"]))
        return out

    def shift_name(self, value):
        d = self.shift_def(value)
        return d["name"] if d else "لم يُحدد شفته"

    def shift_periods_of(self, value):
        d = self.shift_def(value)
        return [tuple(p) for p in d["periods"]] if d else [(720, 1440)]

    @staticmethod
    def shift_periods_text(periods):
        return " و".join(
            "%s–%s" % (shift_clock(a), shift_clock(b))
            for a, b in periods)

    def shift_def_text(self, value):
        d = self.shift_def(value)
        if not d:
            return "لم يُحدد شفته"
        return "%s %s" % (d["name"],
                          self.shift_periods_text(d["periods"]))

    def _validate_shift_def(self, name, periods, exclude_id=None):
        """(اسم, فترات بالدقائق) أو (None, سبب الرفض). فترة أو
        فترتان، الثانية بعد الأولى بلا تداخل، وفترة تعبر منتصف
        الليل مقبولة (نهايتها أصغر من بدايتها فتُحسب لليوم التالي)."""
        name = str(name or "").strip()
        if len(name) < 2 or len(name) > 40:
            return None, "اسم الشفت من حرفين إلى 40 حرفاً."
        for d in self.shift_defs():
            if d["id"] != exclude_id and \
                    normalize(d["name"]) == normalize(name):
                return None, "يوجد شفت بنفس الاسم: %s." % d["name"]
        if not isinstance(periods, (list, tuple)) or \
                len(periods) not in (1, 2):
            return None, "الشفت فترة واحدة أو فترتان."
        out = []
        names = ("الأولى", "الثانية")
        for i, p in enumerate(periods):
            try:
                raw_a, raw_b = p[0], p[1]
            except Exception:
                return None, ("الفترة %s: اكتب دخولها وخروجها "
                              "ساعة:دقائق." % names[i])
            a = (_time_min(parse_day_time(str(raw_a),
                                          allow_24=True))
                 if isinstance(raw_a, str) else
                 raw_a if isinstance(raw_a, int) else None)
            b = (_time_min(parse_day_time(str(raw_b),
                                          allow_24=True))
                 if isinstance(raw_b, str) else
                 raw_b if isinstance(raw_b, int) else None)
            if a is None or not (0 <= a < 1440):
                return None, ("الفترة %s: دخولها «%s» غير صالح، "
                              "اكتبه ساعة:دقائق مثل 09:00."
                              % (names[i], raw_a))
            if b is None or not (0 <= b <= 1440):
                return None, ("الفترة %s: خروجها «%s» غير صالح، "
                              "اكتبه ساعة:دقائق مثل 12:00، "
                              "و12:00 ص تعني منتصف الليل "
                              "و12:00 م تعني الظهر."
                              % (names[i], raw_b))
            if b == 0:
                b = 1440  # 12:00 ص خروجاً = منتصف الليل نهاية اليوم
            if b == a:
                return None, ("الفترة %s: خروجها %s يساوي دخولها "
                              "فلا مدة لها؛ صحّح وقت الخروج."
                              % (names[i], shift_clock(a)))
            if b < a:
                b += 1440  # خروج بعد منتصف الليل لليوم التالي
            if b - a > 18 * 60:
                return None, ("الفترة %s من %s إلى %s أطول من "
                              "18 ساعة؛ إن لم تقصد عبور منتصف "
                              "الليل فصحّح ص/م في وقت الخروج."
                              % (names[i], shift_clock(a),
                                 shift_clock(b)))
            out.append([a, b])
        if len(out) == 2:
            if out[1][0] <= out[0][1]:
                if out[0][1] == 1440:
                    return None, ("الفترة الأولى خروجها 12:00 ليلاً "
                                  "(منتصف الليل) فتتداخل مع "
                                  "الثانية؛ إن قصدت الظهر اختر "
                                  "12:00 م.")
                return None, ("الفترتان متداخلتان: الأولى %s–%s "
                              "والثانية تبدأ %s قبل انتهاء "
                              "الأولى؛ صحّح أوقاتهما."
                              % (shift_clock(out[0][0]),
                                 shift_clock(out[0][1]),
                                 shift_clock(out[1][0])))
            if out[1][1] - out[0][0] > 1440:
                return None, ("فترتا الشفت من %s إلى %s تتجاوزان "
                              "يوماً كاملاً؛ صحّح أوقاتهما."
                              % (shift_clock(out[0][0]),
                                 shift_clock(out[1][1])))
        return (name, out), ""

    def add_custom_shift(self, name, periods, by="", source="البرنامج"):
        """إضافة شفت مخصص؛ يرجع (الرقم, "") أو (None, سبب).
        لا يُقال تم إلا بعد حفظ ملف الشفتات وقراءة تحققه."""
        ok, err = self._validate_shift_def(name, periods)
        if not ok:
            return None, err
        name, periods = ok
        mapping = self.shifts_map()
        custom = mapping.get("_custom_shifts")
        if not isinstance(custom, dict):
            custom = {}
            mapping["_custom_shifts"] = custom
        new_id = 3
        while str(new_id) in custom:
            new_id += 1
        custom[str(new_id)] = {"name": name, "periods": periods,
                               "by": by or "", "archived": False}
        try:
            self._save_shifts_map(mapping)
        except SaveError:
            return None, "لم يُحفظ الشفت على القرص، أعد المحاولة."
        if not self.shift_def(new_id):
            return None, "لم يُحفظ الشفت على القرص، أعد المحاولة."
        self.log("إضافة شفت جديد: %s — أضافه %s"
                 % (self.shift_def_text(new_id), by or "المدير"),
                 source=source)
        return new_id, ""

    def update_custom_shift(self, shift_id, name, periods, by="",
                            source="البرنامج"):
        """تعديل اسم/أوقات شفت مخصص ينعكس على عماله من الآن:
        يوم اليوم يُعاد حسابه بأوقاته المسجلة، والماضي لا يُمس."""
        d = self.shift_def(shift_id)
        if not d or d["builtin"]:
            return False, "الشفتان القياسيان لا يُعدَّلان."
        ok, err = self._validate_shift_def(
            name, periods, exclude_id=d["id"])
        if not ok:
            return False, err
        name, periods = ok
        old_text = self.shift_def_text(d["id"])
        mapping = self.shifts_map()
        rec = mapping["_custom_shifts"][str(d["id"])]
        rec["name"], rec["periods"] = name, periods
        rec["by"] = by or rec.get("by", "")
        rec["archived"] = False
        try:
            self._save_shifts_map(mapping)
        except SaveError:
            return False, "لم يُحفظ تعديل الشفت على القرص، أعد المحاولة."
        today = datetime.date.today()
        if today.day in period_days(self.year, self.month) and \
                self._period_of_date(today) == (self.year, self.month):
            for idx, emp in enumerate(self.employees):
                if self.shift_of(idx) == d["id"] and \
                        emp.get("punches", {}).get(str(today.day)):
                    self._recalc_day(idx, today.day, source=source)
            self.save()
        self.log("تعديل شفت: «%s» صار «%s» — عدّله %s، وينعكس "
                 "على عماله من الآن والماضي كما هو"
                 % (old_text, self.shift_def_text(d["id"]),
                    by or "المدير"), source=source)
        return True, ""

    def archive_custom_shift(self, shift_id, by="", source="البرنامج"):
        """أرشفة شفت مخصص: ممنوعة وفيه عمال أو تغيير معلّق إليه،
        فيُنقل عماله أولاً. لا حذف أبداً: تاريخه يبقى باسمه."""
        d = self.shift_def(shift_id)
        if not d or d["builtin"]:
            return False, "الشفتان القياسيان لا يُؤرشفان."
        workers = [emp_number(i) for i, e in enumerate(self.employees)
                   if e.get("name", "").strip()
                   and self.shift_of(i) == d["id"]]
        pend = self.shifts_map().get("_pending_shift") or {}
        pending = [k for k, v in pend.items()
                   if isinstance(v, dict) and v.get("value") == d["id"]]
        if workers or pending:
            return False, ("في الشفت عمال (%s)، انقلهم لشفت آخر "
                           "أولاً ثم أرشفه."
                           % "، ".join(str(x) for x in workers + pending))
        mapping = self.shifts_map()
        mapping["_custom_shifts"][str(d["id"])]["archived"] = True
        try:
            self._save_shifts_map(mapping)
        except SaveError:
            return False, "لم تُحفظ الأرشفة على القرص، أعد المحاولة."
        self.log("أرشفة شفت: %s — أرشفه %s، وتاريخه باقٍ باسمه"
                 % (self.shift_def_text(d["id"]), by or "المدير"),
                 source=source)
        return True, ""

    def shift_groups(self, indexes=None):
        """[(تعريف الشفت أو None, [أرقام الخانات])] مرتبة ببداية
        أول فترة ثم الاسم، والأرقام تصاعدياً داخل المجموعة،
        ولم يُحدد شفته أخيراً. مصدر التجميع الواحد لكل مكان."""
        if indexes is None:
            indexes = [i for i, e in enumerate(self.employees)
                       if e.get("name", "").strip()]
        by_shift = {}
        for idx in sorted(indexes):
            by_shift.setdefault(self.shift_of(idx), []).append(idx)
        out = [(d, by_shift[d["id"]]) for d in
               self.shift_defs(include_archived=True)
               if by_shift.get(d["id"])]
        if by_shift.get(None):
            out.append((None, by_shift[None]))
        return out

    def set_shifts(self, idx, value, by=None):
        """حفظ شفتات العامل في ملف خاص بها حتى لا تضيع بأي حفظ آخر.
        اسم من عيّن الشفت يُحفظ معه في الملف نفسه (المزامن سحابياً)
        حتى يظهر لمن يكرر الاختيار ولو بعد إعادة تشغيل."""
        if not self.valid_shift(value, allow_archived=False):
            raise ValueError("شفت غير موجود أو مؤرشف: %s" % value)
        mapping = self.shifts_map()
        mapping[str(emp_number(idx))] = int(value)
        pend = mapping.get("_pending_shift")
        if isinstance(pend, dict):
            pend.pop(str(emp_number(idx)), None)
        if by:
            assigned = mapping.get("_assigned_by")
            if not isinstance(assigned, dict):
                assigned = {}
            assigned[str(emp_number(idx))] = by
            mapping["_assigned_by"] = assigned
        self._save_shifts_map(mapping)
        self.employees[idx]["shifts"] = int(value)
        self.save()

    def shift_of(self, idx):
        """شفت العامل المضبوط له، أو None إن لم يُضبط بعد."""
        value = self.shifts_map().get(str(emp_number(idx)))
        return int(value) if self.valid_shift(value) else None

    def shift_assigned_by(self, idx):
        """اسم المشرف الذي عيّن شفت العامل، أو '' إن لم يُعرف."""
        assigned = self.shifts_map().get("_assigned_by")
        if isinstance(assigned, dict):
            return assigned.get(str(emp_number(idx)), "") or ""
        return ""

    def pending_shift(self, idx):
        """تغيير شفت يسري من بكرة: {value, effective, by} أو None."""
        pend = self.shifts_map().get("_pending_shift")
        if isinstance(pend, dict):
            rec = pend.get(str(emp_number(idx)))
            if isinstance(rec, dict) and \
                    self.valid_shift(rec.get("value"),
                                     allow_archived=False) \
                    and rec.get("effective"):
                return rec
        return None

    def set_pending_shift(self, idx, value, by=None, effective=None):
        """حفظ تغيير الشفت ليسري من بكرة؛ اليوم يبقى على القديم
        كاملاً، وآخر اختيار قبل بكرة يحل محل الأول."""
        if effective is None:
            effective = datetime.date.today() + datetime.timedelta(days=1)
        mapping = self.shifts_map()
        pend = mapping.get("_pending_shift")
        if not isinstance(pend, dict):
            pend = {}
            mapping["_pending_shift"] = pend
        pend[str(emp_number(idx))] = {
            "value": int(value), "effective": effective.isoformat(),
            "by": by or ""}
        self._save_shifts_map(mapping)

    def apply_pending_shifts(self, today=None, now=None):
        """تطبيق ما حان سريانه؛ يعمل عند الفتح ولو أُغلق البرنامج
        عند منتصف الليل ثم فُتح بكرة، وفي الفحوص الدورية.
        لا يسري قبل 6 صباحاً من يومه حتى يخرج عامل آخر الليل
        على شفته القديم حاضراً كاملاً."""
        if now is not None:
            today = now.date()
        elif today is None:
            now = datetime.datetime.now()
            today = now.date()
        mapping = self.shifts_map()
        pend = mapping.get("_pending_shift")
        if not isinstance(pend, dict) or not pend:
            return []
        applied = []
        for key in list(pend):
            rec = pend.get(key) or {}
            try:
                eff = datetime.date.fromisoformat(rec.get("effective", ""))
            except Exception:
                continue
            if eff > today or not self.valid_shift(rec.get("value")):
                continue
            if eff == today and now is not None and now.hour < 6:
                continue
            mapping[key] = int(rec["value"])
            if rec.get("by"):
                assigned = mapping.get("_assigned_by")
                if not isinstance(assigned, dict):
                    assigned = {}
                    mapping["_assigned_by"] = assigned
                assigned[key] = rec["by"]
            pend.pop(key, None)
            applied.append((key, int(rec["value"]), rec.get("by", "")))
        if applied:
            self._save_shifts_map(mapping)
            for key, value, by in applied:
                idx = int(key) - NUMBER_BASE
                if 0 <= idx < len(self.employees):
                    self.employees[idx]["shifts"] = value
                    name = self.employees[idx].get("name", "")
                else:
                    name = ""
                self.log("سريان تغيير شفت رقم %s — %s إلى %s من اليوم"
                         % (key, name, self.shift_name(value)),
                         source=by or "البرنامج")
        return applied

    def pending_shift_note(self, idx):
        rec = self.pending_shift(idx)
        if not rec:
            return ""
        try:
            eff = datetime.date.fromisoformat(rec["effective"])
            when = ("بكرة" if eff == datetime.date.today()
                    + datetime.timedelta(days=1)
                    else "%d/%d" % (eff.day, eff.month))
        except Exception:
            when = rec["effective"]
        return "يتغير شفته إلى %s من %s" % (
            self.shift_name(rec["value"]), when)

    def clear_shift(self, idx):
        """تفريغ شفت خانة ومن عيّنه وعلامة إشعاره: العامل الجديد
        على الرقم نفسه لا يرث شفت من قبله."""
        mapping = self.shifts_map()
        mapping.pop(str(emp_number(idx)), None)
        for key in ("_assigned_by", "_no_shift_notified",
                    "_pending_shift"):
            meta = mapping.get(key)
            if isinstance(meta, dict):
                meta.pop(str(emp_number(idx)), None)
        self._save_shifts_map(mapping)

    def no_shift_notified(self, idx, name):
        """هل أُرسل إشعار بلا شفت لهذا العامل بهذا الاسم من قبل؟"""
        notified = self.shifts_map().get("_no_shift_notified")
        return (isinstance(notified, dict)
                and notified.get(str(emp_number(idx))) == name)

    def mark_no_shift_notified(self, idx, name):
        mapping = self.shifts_map()
        notified = mapping.get("_no_shift_notified")
        if not isinstance(notified, dict):
            notified = {}
        notified[str(emp_number(idx))] = name
        mapping["_no_shift_notified"] = notified
        self._save_shifts_map(mapping)

    def unmark_no_shift_notified(self, idx):
        mapping = self.shifts_map()
        notified = mapping.get("_no_shift_notified")
        if isinstance(notified, dict):
            notified.pop(str(emp_number(idx)), None)
            self._save_shifts_map(mapping)

    def absent_alerts(self):
        """حالة إشعارات «لم يحضر»: من أُرسل له ومن عولج وبماذا.
        في ملف الشفتات المزامن سحابياً حتى لا يتكرر الإشعار
        بإعادة تشغيل ولا من الجهاز الآخر. معرّفات الرسائل وحدها
        محلية في ملف البوت ولا تدخل السحابة."""
        alerts = self.shifts_map().get("_absent_alerts")
        return alerts if isinstance(alerts, dict) else {}

    def save_absent_alerts(self, alerts):
        mapping = self.shifts_map()
        # تنقية القديم: آخر ثلاثة أيام فقط حتى لا يكبر الملف
        keys = sorted(alerts)
        for key in keys[:-12]:
            alerts.pop(key, None)
        mapping["_absent_alerts"] = alerts
        self._save_shifts_map(mapping)

    def noexit_alerts(self):
        alerts = self.shifts_map().get("_noexit_alerts")
        return alerts if isinstance(alerts, dict) else {}

    def save_noexit_alerts(self, alerts):
        mapping = self.shifts_map()
        keys = sorted(alerts)
        for key in keys[:-12]:
            alerts.pop(key, None)
        mapping["_noexit_alerts"] = alerts
        self._save_shifts_map(mapping)

    def shift_label(self, idx):
        return self.shift_name(self.shift_of(idx))

    def apply_shifts(self):
        mapping = self.shifts_map()
        for i, emp in enumerate(self.employees):
            value = mapping.get(str(emp_number(i)))
            if self.valid_shift(value):
                emp["shifts"] = int(value)

    def _apply_roster(self, employees, names):
        """ترتيب كشف على أسماء كشف آخر، وحضور كل عامل يتبع اسمه."""
        by_name = {}
        for emp in employees:
            name = emp.get("name", "").strip()
            if name and name not in by_name:
                by_name[name] = emp
        result = []
        for name in names:
            emp = by_name.pop(name, None)
            if emp is None:
                emp = {"name": name, "off": "", "section": "الرجال",
                       "days": {}}
            emp["name"] = name
            result.append(emp)
        while len(result) < 100:
            result.append({"name": "", "off": "", "section": "الرجال",
                           "days": {}})
        return result[:100]

    def load(self):
        data = self._read_file()
        sheet2 = self._sheet2(data)
        # يفتح دائماً على فترة اليوم (26 من الشهر الماضي إلى 25 الحالي
        # أو العكس)، والتنقل بين الشهور بالأزرار.
        self.year, self.month = today_period()
        self._ensure_period(sheet2)
        period = sheet2["periods"][period_key(self.year, self.month)]
        # إصلاح مرة واحدة: كشف الشهر الجديد أخذ أسماء قديمة قبل
        # حذف/إزالة عمال في الشهر الذي قبله، فيعتمد ترتيب الشهر
        # السابق وحضور كل عامل يتبع اسمه.
        marker = os.path.join(BASE, "kashf2_roster_sync.json")
        seeded = {}
        if os.path.exists(marker):
            try:
                seeded = json.loads(open(marker, encoding="utf-8").read())
            except Exception:
                seeded = {}
        key = period_key(self.year, self.month)
        if False and seeded.get("seeded") != key:
            earlier = [k for k in sorted(sheet2["periods"]) if k < key]
            if earlier:
                prev = sheet2["periods"][earlier[-1]]["employees"]
                names = [e.get("name", "") for e in prev]
                if names != [e.get("name", "")
                             for e in period["employees"]]:
                    period["employees"] = self._apply_roster(
                        period["employees"], names)
                    self._ensure_period(sheet2)
            with open(marker, "w", encoding="utf-8") as f:
                json.dump({"seeded": key}, f)
        self.employees = period["employees"]
        try:
            self._cleanup_bogus_periods(sheet2)
        except Exception:
            pass
        try:
            self.heal_forward_once()
        except Exception:
            pass
        try:
            self.backfill_punch_by_once()
        except Exception:
            pass
        self.reset_shifts_once()
        self.apply_shifts()
        self.apply_pending_shifts()
        self.apply_shifts()
        self._set_baseline()
        self._remember_good(self._read_file())

    def backfill_punch_by_once(self):
        """استرجاع مشرف كل خانة وقت من السجل النصي مرة واحدة:
        ما يثبت فقط بمطابقة الرقم والاسم واليوم والوقت الحالي
        في الخانة، وبلا تخمين وبلا دهس قيمة موجودة. نسخة
        احتياطية كاملة قبل أي كتابة على البيانات."""
        data, _fp = self._read_fresh()
        sheet2 = self._sheet2(data)
        if sheet2.get("punch_by_backfilled_3_16"):
            return 0
        periods = sheet2.get("periods", {})
        changed = 0

        def find_emp(period, number, name):
            emps = period.get("employees") or []
            idx = number - NUMBER_BASE
            if 0 <= idx < len(emps) and \
                    emps[idx].get("name", "").strip() == name:
                return emps[idx]
            hits = [e for e in emps
                    if e.get("name", "").strip() == name]
            return hits[0] if len(hits) == 1 else None

        def put(emp, day, slot, source):
            nonlocal changed
            if not emp or slot not in PUNCH_SLOTS:
                return
            if not (emp.get("punches", {}).get(str(day), {})
                    .get(slot)):
                return
            if punch_by_of(emp, day, slot):
                return
            set_punch_by(emp, day, slot, source)
            changed += 1

        # تصحيحات النسيان المحفوظة أصلاً: من عدّل وسببه يقين
        for period in periods.values():
            for emp in period.get("employees", []):
                punches_all = emp.get("punches", {}) or {}
                for day, items in (emp.get("corrections", {})
                                   or {}).items():
                    if not isinstance(items, list):
                        continue
                    punches = punches_all.get(str(day), {})
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        kind = item.get("kind")
                        actual = parse_clock_time(
                            item.get("actual", ""))
                        if kind not in ("in", "out") or not actual:
                            continue
                        slots = [sl for sl in PUNCH_SLOTS
                                 if sl.startswith(kind)
                                 and punches.get(sl) == actual]
                        if len(slots) != 1:
                            continue
                        slot = slots[0]
                        by = str(item.get("by") or "")
                        put(emp, day, slot,
                            ("البوت — " + by) if by and by != "البرنامج"
                            else "البرنامج")
                        if not punch_edited_of(emp, day, slot):
                            set_punch_edited(
                                emp, day, slot, by,
                                item.get("reason", ""),
                                item.get("corrected_at", ""))
                            changed += 1
        # السجل النصي بترتيبه: آخر سجل مطابق للوقت الحالي هو
        # صاحب الخانة، والملغي لا يطابق وقتاً باقياً فلا يعود
        punch_re = re.compile(
            r"^(دخول|خروج)( الشفت الثاني)?(?: متأخر \d+ دقيقة)? "
            r"رقم (\d+) — (.+?) — يوم (\d+) \((\d+)/(\d+)\)"
            r" — الساعة (.+?)(?: — أُلغي غياب الشفت .*)?$")
        manual_re = re.compile(
            r"^تحضير رقم (\d+) — (.+?): حاضر — يوم (\d+) "
            r"\((\d+)/(\d+)\) — الساعة (.+)$")
        reason_re = re.compile(
            r"^سبب خروج مبكر رقم (\d+) — (.+?) يوم (\d+): (.+)$")
        # فترة السجل (شهر/سنة) في السطر هي شهر بداية الفترة،
        # ومفتاحها في البيانات بسنة وشهر نهايتها
        for entry in self.log_list():
            if not isinstance(entry, dict):
                continue
            action = str(entry.get("action") or "")
            source = str(entry.get("source") or "البرنامج")
            m = punch_re.match(action)
            if m:
                kind = "in" if m.group(1) == "دخول" else "out"
                number, name = int(m.group(3)), m.group(4).strip()
                day = int(m.group(5))
                month, year = int(m.group(6)), int(m.group(7))
                when = parse_clock_time(m.group(8).strip())
                if not when:
                    continue
                period = periods.get(period_key(year, month))
                if not period:
                    continue
                emp = find_emp(period, number, name)
                if not emp:
                    continue
                punches = emp.get("punches", {}).get(str(day), {})
                if m.group(2):
                    slot = kind + "2"
                    if punches.get(slot) == when:
                        # السجل اللاحق المطابق يثبت صاحبه ولو
                        # سبقه استرجاع آخر لنفس الخانة
                        if punch_by_of(emp, day, slot) != source:
                            _punch_meta_store(
                                emp, "punch_by", day)[slot] = source
                            changed += 1
                else:
                    slots = [sl for sl in PUNCH_SLOTS
                             if sl.startswith(kind)
                             and punches.get(sl) == when]
                    if len(slots) == 1:
                        slot = slots[0]
                        if punch_by_of(emp, day, slot) != source:
                            _punch_meta_store(
                                emp, "punch_by", day)[slot] = source
                            changed += 1
                continue
            m = manual_re.match(action)
            if m:
                number, name = int(m.group(1)), m.group(2).strip()
                day = int(m.group(3))
                month, year = int(m.group(4)), int(m.group(5))
                when = parse_clock_time(m.group(6).strip())
                period = periods.get(period_key(year, month))
                emp = find_emp(period, number, name) if period else None
                if emp and when and emp.get("punches", {}).get(
                        str(day), {}).get("in1") == when:
                    if punch_by_of(emp, day, "in1") != source:
                        _punch_meta_store(
                            emp, "punch_by", day)["in1"] = source
                        changed += 1
                continue
            m = reason_re.match(action)
            if m:
                number, name = int(m.group(1)), m.group(2).strip()
                day = int(m.group(3))
                # لا شهر في سطر السبب: تاريخ السجل نفسه يحدد فترته
                stamp = str(entry.get("time") or "")[:10]
                try:
                    when_date = datetime.date.fromisoformat(stamp)
                except Exception:
                    continue
                year, month = self._period_of_date(when_date)
                period = periods.get(period_key(year, month))
                emp = find_emp(period, number, name) if period else None
                if emp and emp.get("exit_reasons", {}).get(
                        str(day)) == m.group(4).strip():
                    store = emp.setdefault("exit_reason_by", {})
                    if isinstance(store, dict) and \
                            store.get(str(day)) != source:
                        store[str(day)] = source
                        changed += 1
        sheet2["punch_by_backfilled_3_16"] = True
        backup = os.path.join(
            script_dir(), "kashf_data_before_punch_by_3_16.json")
        if os.path.exists(DATA_FILE) and not os.path.exists(backup):
            shutil.copy(DATA_FILE, backup)
        _atomic_write_json(DATA_FILE, data)
        self._file_cache = data
        self._file_stamp = self._stamp(DATA_FILE)
        self._loaded_fingerprint = self._fingerprint(DATA_FILE)
        key = period_key(self.year, self.month)
        period = sheet2.get("periods", {}).get(key)
        if period is not None:
            self.employees = period["employees"]
        if changed:
            self.log("استرجاع مشرف كل خانة وقت من السجل: %d خانة "
                     "ثبتت، ونسخة احتياطية قبلها محفوظة" % changed)
        return changed

    def _cleanup_bogus_periods(self, sheet2):
        """تنظيف مرة واحدة: فترات وهمية قبل 2026-09 أنشأها
        رجوع الخروج المكرر بالشهور بلا نهاية (30 فترة من
        2024-03) فتضخم الملف وبطّأ كل حفظ. تُحذف فقط إن
        خلت تماماً من أي حضور/أوقات/تصحيحات/إجازات، وبعد
        نسخة احتياطية كاملة من الملف قبل الحذف."""
        if sheet2.get("bogus_periods_cleaned_2_86"):
            return 0
        periods = sheet2.get("periods", {})
        bogus = []
        for key in sorted(periods):
            if key >= "2026-09":
                continue
            empty = True
            for emp in periods[key].get("employees", []):
                if any(emp.get("days", {}).values()) or \
                        emp.get("punches") or emp.get("times") or \
                        emp.get("corrections") or \
                        emp.get("day_schedules") or \
                        emp.get("night_exceptions") or \
                        leave_records(emp):
                    empty = False
                    break
            if empty:
                bogus.append(key)
        sheet2["bogus_periods_cleaned_2_86"] = True
        if bogus:
            try:
                shutil.copy(DATA_FILE, os.path.join(
                    script_dir(),
                    "kashf_data_before_cleanup_2_86.json"))
            except Exception:
                pass
            for key in bogus:
                periods.pop(key, None)
        self.save()
        if bogus:
            self.log("تنظيف %d فترة وهمية أنشأها عطل الخروج "
                     "المكرر، ونسخة احتياطية قبلها محفوظة"
                     % len(bogus))
        return len(bogus)

    def adopt_previous_roster(self):
        """اعتماد عمال وترتيب الشهر السابق في هذا الكشف."""
        data = self._read_file()
        sheet2 = self._sheet2(data)
        key = period_key(self.year, self.month)
        earlier = [k for k in sorted(sheet2["periods"]) if k < key]
        if not earlier:
            return 0
        prev = sheet2["periods"][earlier[-1]]["employees"]
        names = [e.get("name", "") for e in prev]
        self.employees = self._apply_roster(self.employees, names)
        self.save()
        self.log("اعتماد عمال وترتيب الشهر السابق في كشف %s" % key)
        return sum(1 for n in names if n.strip())

    def _ensure_period(self, sheet2):
        self._ensure_period_in(sheet2, self.year, self.month)

    def _ensure_period_in(self, sheet2, year, month):
        key = period_key(year, month)
        periods = sheet2.setdefault("periods", {})
        if key not in periods:
            periods[key] = {"year": year, "month": month,
                            "employees": self._roster(sheet2)}
        days = [str(d) for d in period_days(year, month)]
        # خانات الأرقام من 1001 إلى 1100 كاملة (100 خانة)
        while len(periods[key]["employees"]) < 100:
            periods[key]["employees"].append(
                {"name": "", "off": "", "section": "الرجال", "days": {}})
        if (len(periods[key]["employees"]) > 100
                and not periods[key]["employees"][100].get(
                    "name", "").strip()):
            periods[key]["employees"] = periods[key]["employees"][:100]
        for emp in periods[key]["employees"]:
            emp.setdefault("name", "")
            emp.setdefault("off", "")
            emp.setdefault("section", "الرجال")
            emp.setdefault("days", {})
            for d in days:
                emp["days"].setdefault(d, "")
            self._apply_leaves_emp(emp, year, month)

    def switch(self, year, month):
        # قبل التبديل: أي تعديل غير محفوظ في الفترة الحالية يُحفظ
        # فيها أولاً، لا ينتقل ولا يضيع
        if self._batch_dirty and not self._batch_depth:
            self.save()
        elif self._baseline_employees is not None and \
                self.employees != self._baseline_employees and \
                not self._batch_depth:
            self.save()
        self.year, self.month = year, month
        data = self._read_file()
        sheet2 = self._sheet2(data)
        self._ensure_period(sheet2)
        self.employees = sheet2["periods"][period_key(year, month)]["employees"]
        self.apply_shifts()
        self._set_baseline()
        self.save()

    def employees_for_date(self, date):
        """عمال فترة تاريخ معين دون تبديل الكشف المعروض، لحد
        الشهر: فجر يوم 26 عمال أمس 25 في الفترة السابقة."""
        year, month = self._period_of_date(date)
        if (year, month) == (self.year, self.month):
            return self.employees
        data = self._read_file()
        period = self._sheet2(data).get("periods", {}).get(
            period_key(year, month)) or {}
        employees = period.get("employees") or []
        mapping = self.shifts_map()
        for i, emp in enumerate(employees):
            value = mapping.get(str(emp_number(i)))
            if self.valid_shift(value):
                emp["shifts"] = int(value)
        return employees

    def save(self):
        if self._batch_depth:
            self._batch_dirty = True
            return
        with _FILE_LOCK:
            last = None
            for _attempt in range(3):  # إعادة محاولة تلقائية
                try:
                    self._save_locked()
                    self._batch_dirty = False
                    if self._batch_log_dirty:
                        self._write_log()
                        self._batch_log_dirty = False
                    return
                except Exception as exc:
                    last = exc
                    time.sleep(0.05)
            self._batch_dirty = True  # يبقى متسخاً: الحفظ التالي يحاول
            raise SaveError("لم يُحفظ ملف البيانات: %s" % last)

    def _save_locked(self):
        """يكتب قسم الأجانب فقط. قبل الاستبدال يقارن بصمة الملف
        بما حُمّل: إن كتب كاتب ثانٍ أعيدت القراءة ودُمج تعديلنا
        على نسخته الطازجة بدل دهس فترة كاملة. الكتابة ذرية
        بملف مؤقت فريد وfsync، وبعدها قراءة تحقق من القرص."""
        fresh, fp = self._read_fresh()
        fresh, _wiped = self._guard_wipe(fresh)
        if _wiped:
            try:
                self.log("رُفضت كتابة خارجية ممسوحة عند الحفظ، "
                         "واستُعيدت بيانات الأجانب من الذاكرة")
            except Exception:
                pass
        sheet2 = self._sheet2(fresh)
        key = period_key(self.year, self.month)
        periods = sheet2.setdefault("periods", {})
        current = periods.get(key) or {}
        theirs = current.get("employees") or []
        if self._baseline_key == key and \
                self._baseline_employees is not None:
            merged = _merge3(self._baseline_employees,
                             self.employees, theirs)
        else:
            merged = self.employees
        periods[key] = {"year": self.year, "month": self.month,
                        "employees": merged}
        sheet2.setdefault("current_period", key)
        back = _atomic_write_json(DATA_FILE, fresh)
        # اعتماد المدموج مع الحفاظ على هوية خاناتنا التي لم تتغير
        back_emps = back["sheets"]["sheet2"]["periods"][key]["employees"]
        if back_emps != merged:
            raise SaveError("قراءة التحقق لا تطابق الفترة المحفوظة")
        if merged is not self.employees:
            for i, emp in enumerate(merged):
                if i < len(self.employees) and emp == self.employees[i]:
                    merged[i] = self.employees[i]
            self.employees = merged
        self._file_cache = fresh
        self._file_stamp = self._stamp(DATA_FILE)
        self._loaded_fingerprint = self._fingerprint(DATA_FILE)
        self._set_baseline()
        self._remember_good(fresh)
        now = time.time()
        if now - self._last_backup >= 60:
            self._last_backup = now
            try:
                shutil.copy(DATA_FILE, os.path.join(
                    script_dir(), "kashf_data_backup.json"))
            except Exception:
                pass
        if self.on_save:
            try:
                self.on_save()
            except Exception:
                pass

    def verify_on_disk(self, idx, day, kind=None, time_text=None,
                       status=None, date=None):
        """قراءة تحقق متجاوزة الكاش: العامل واليوم والوقت كما
        كُتبت فعلاً على القرص، في فترة التاريخ إن أُعطي."""
        fresh, _fp = self._read_fresh()
        if date is not None:
            year, month = self._period_of_date(date)
        else:
            year, month = self.year, self.month
        period = self._sheet2(fresh).get("periods", {}).get(
            period_key(year, month)) or {}
        emps = period.get("employees") or []
        if not (0 <= idx < len(emps)):
            return False
        emp = emps[idx]
        if not emp.get("name", "").strip():
            return False
        if status is not None:
            return emp.get("days", {}).get(str(day), "") == status
        punches = emp.get("punches", {}).get(str(day), {})
        slots = ("in1", "in2") if kind == "in" else ("out1", "out2")
        return any(punches.get(slot) == time_text for slot in slots)

    def verify_many_on_disk(self, checks, date=None):
        """قراءة تحقق واحدة لدفعة كاملة: [(idx, day, kind,
        time_text, status)] ويرجع أرقام من لم يوجد على القرص."""
        fresh, _fp = self._read_fresh()
        if date is not None:
            year, month = self._period_of_date(date)
        else:
            year, month = self.year, self.month
        period = self._sheet2(fresh).get("periods", {}).get(
            period_key(year, month)) or {}
        emps = period.get("employees") or []
        bad = []
        for idx, day, kind, time_text, status in checks:
            if not (0 <= idx < len(emps)):
                bad.append(emp_number(idx))
                continue
            emp = emps[idx]
            if status is not None:
                ok = emp.get("days", {}).get(str(day), "") == status
            else:
                punches = emp.get("punches", {}).get(str(day), {})
                slots = ("in1", "in2") if kind == "in" else ("out1", "out2")
                ok = any(punches.get(slot) == time_text for slot in slots)
            if not ok:
                bad.append(emp_number(idx))
        return bad

    def verify_exception_on_disk(self, idx, day, date=None):
        fresh, _fp = self._read_fresh()
        if date is not None:
            year, month = self._period_of_date(date)
        else:
            year, month = self.year, self.month
        period = self._sheet2(fresh).get("periods", {}).get(
            period_key(year, month)) or {}
        emps = period.get("employees") or []
        if not (0 <= idx < len(emps)):
            return False
        return bool(today_exception_of(emps[idx], int(day)))

    def propagate_worker_forward(self, name, idx, from_key=None):
        """العامل المضاف يظهر في كل الفترات التالية لفترة إضافته،
        بنفس رقمه إن كان فارغاً، وإلا أول خانة فارغة مع تسجيل.
        لا مساس بحضور أي فترة ولا حذف ولا إعادة ترتيب."""
        name = (name or "").strip()
        if not name:
            return 0
        from_key = from_key or period_key(self.year, self.month)
        data, _fp = self._read_fresh()
        sheet2 = self._sheet2(data)
        periods = sheet2.get("periods", {})
        added = 0
        for key in sorted(periods):
            if key <= from_key:
                continue
            emps = periods[key].setdefault("employees", [])
            while len(emps) < 100:
                emps.append({"name": "", "off": "", "section": "الرجال",
                             "days": {}})
            if any(e.get("name", "").strip() == name for e in emps):
                continue
            target = idx
            if not (0 <= target < len(emps)) or emps[target].get(
                    "name", "").strip():
                target = next((i for i, e in enumerate(emps)
                               if not e.get("name", "").strip()), None)
                if target is None:
                    self.log("تعذر إظهار %s في كشف %s: الكشف ممتلئ"
                             % (name, key))
                    continue
                self.log("أُظهر %s في كشف %s برقم %d لأن رقمه %d مشغول"
                         % (name, key, emp_number(target),
                            emp_number(idx)))
            emps[target] = {"name": name, "off": "", "section": "الرجال",
                            "days": {}, "times": {}, "punches": {},
                            "marked_by": {}, "corrections": {},
                            "night_exceptions": {}, "day_schedules": {}}
            added += 1
        if added:
            _atomic_write_json(DATA_FILE, data)
            self._remember_good(data)
            self._file_cache = data
            self._file_stamp = self._stamp(DATA_FILE)
            self._loaded_fingerprint = self._fingerprint(DATA_FILE)
        return added

    def clear_worker_forward(self, name, from_key=None):
        """حذف/إزالة/تصفية عامل تفرّغ خانته في الشهور التالية فقط،
        وتبقى فارغة حتى يملأها عامل جديد. الماضي لا يُمس."""
        name = (name or "").strip()
        if not name:
            return 0
        from_key = from_key or period_key(self.year, self.month)
        data, _fp = self._read_fresh()
        periods = self._sheet2(data).get("periods", {})
        cleared = 0
        for key in sorted(periods):
            if key <= from_key:
                continue
            for i, e in enumerate(periods[key].get("employees", [])):
                if e.get("name", "").strip() == name:
                    periods[key]["employees"][i] = {
                        "name": "", "off": "", "section": "الرجال",
                        "days": {}, "times": {}, "punches": {},
                        "marked_by": {}, "corrections": {},
                        "night_exceptions": {}, "day_schedules": {}}
                    cleared += 1
        if cleared:
            _atomic_write_json(DATA_FILE, data)
            self._remember_good(data)
            self._file_cache = data
            self._file_stamp = self._stamp(DATA_FILE)
            self._loaded_fingerprint = self._fingerprint(DATA_FILE)
        return cleared

    def heal_forward_once(self):
        """إصلاح مرة واحدة: عمال فترة اليوم المضافون قبل هذا الإصلاح
        يظهرون في الفترات التالية الموجودة. المحذوف والمزال والمصفّى
        لا يعود، ولا حضور يُمس."""
        data = self._read_file()
        sheet2 = self._sheet2(data)
        if sheet2.get("forward_healed_2_71"):
            return 0
        key = period_key(self.year, self.month)
        excluded = {r.get("name", "").strip()
                    for r in self.removed_list() + self.settled_list()}
        total = 0
        for idx, emp in enumerate(self.employees):
            name = emp.get("name", "").strip()
            if name and name not in excluded:
                total += self.propagate_worker_forward(name, idx, key)
        data = self._read_file()
        sheet2 = self._sheet2(data)
        sheet2["forward_healed_2_71"] = True
        _atomic_write_json(DATA_FILE, data)
        self._file_cache = data
        self._file_stamp = self._stamp(DATA_FILE)
        self._loaded_fingerprint = self._fingerprint(DATA_FILE)
        if total:
            self.log("إصلاح ظهور العمال في الشهور التالية: %d خانة" % total)
        return total

    def log_list(self):
        stamp = self._stamp(LOG_FILE)
        if stamp is None:
            return self._log_cache or []
        if self._log_cache is not None and stamp == self._log_stamp:
            return self._log_cache
        try:
            with open(LOG_FILE, encoding="utf-8") as f:
                entries = json.load(f)
        except Exception:
            return []
        self._log_cache, self._log_stamp = entries, stamp
        if self._log_baseline is None:
            self._log_baseline = copy.deepcopy(entries)
        return entries

    def _write_log(self):
        with _FILE_LOCK:
            last = None
            for _attempt in range(3):
                try:
                    fresh, _fp = self._read_fresh(LOG_FILE)
                    if not isinstance(fresh, list):
                        fresh = []
                    baseline = self._log_baseline or []
                    ours = self._log_cache or []
                    new = ours[len(baseline):] \
                        if ours[:len(baseline)] == baseline else \
                        [e for e in ours if e not in fresh]
                    merged = fresh + [e for e in new if e not in fresh
                                      or new.count(e) > fresh.count(e)]
                    _atomic_write_json(LOG_FILE, merged)
                    self._log_cache = merged
                    self._log_stamp = self._stamp(LOG_FILE)
                    self._log_baseline = copy.deepcopy(merged)
                    return
                except Exception as exc:
                    last = exc
                    time.sleep(0.05)
            raise SaveError("لم يُحفظ السجل: %s" % last)

    def log(self, action, source="البرنامج"):
        entries = self.log_list()
        entries.append({
            "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source": source, "action": action})
        self._log_cache = entries
        if self._batch_depth:
            self._batch_log_dirty = True
            return
        self._write_log()


    def add_violation(self, idx, day, kind, note, amount=None,
                      by="", source="البرنامج", date=None,
                      time_text=""):
        """تسجيل مخالفة/إنذار/خصم بملاحظة إلزامية وحفظ متحقق.
        يرجع السجل أو None إن رُفض (بلا ملاحظة أو مبلغ خاطئ)."""
        emp = self.employees[idx]
        note = str(note or "").strip()
        if kind not in VIOLATION_KINDS or not note:
            return None
        if kind == "deduction":
            amount = parse_amount(amount)
            if amount is None:
                return None
        else:
            amount = None
        when = date or period_date(self.year, self.month, int(day))
        record = {"id": "%s-%d-%d" % (
                      when.isoformat(), emp_number(idx),
                      int(time.time() * 1000) % 100000000),
                  "date": when.isoformat(), "day": int(day),
                  "kind": kind, "amount": amount, "note": note,
                  "by": by or "", "time": time_text or ""}
        emp.setdefault("violations", []).append(record)
        try:
            self.save()
            fresh, _fp = self._read_fresh()
            sheet2 = self._sheet2(fresh)
            period = sheet2.get("periods", {}).get(
                period_key(self.year, self.month), {})
            saved = period.get("employees", [])[idx]
            if record["id"] not in [v.get("id") for v in
                                    violations_of(saved)]:
                raise SaveError("قراءة التحقق لا تجد المخالفة")
        except Exception:
            emp["violations"] = [v for v in emp.get("violations", [])
                                 if v.get("id") != record["id"]]
            raise
        self.log("تسجيل %s" % violation_text(
            emp_number(idx), emp.get("name", ""), record),
            source=source)
        return record

    def cancel_violation(self, idx, record_id, by="",
                         source="البرنامج"):
        """إلغاء مخالفة/إنذار/خصم مسجل، ويُسجل في السجل."""
        emp = self.employees[idx]
        found = [v for v in violations_of(emp)
                 if v.get("id") == record_id]
        if not found:
            return None
        record = found[0]
        emp["violations"] = [v for v in emp.get("violations", [])
                             if v.get("id") != record_id]
        if not emp["violations"]:
            emp.pop("violations", None)
        self.save()
        self.log("إلغاء %s — بواسطة %s" % (
            violation_text(emp_number(idx), emp.get("name", ""),
                           record), by or "البرنامج"),
            source=source)
        return record

    def violations_report(self, day=None):
        """أسطر تقرير المخالفات: اليوم أو الشهر، ومجموع الخصم."""
        lines, total = [], 0.0
        for i, emp in enumerate(self.data_employees()):
            name = emp.get("name", "").strip()
            if not name:
                continue
            for item in violations_of(emp, day):
                lines.append(violation_text(emp_number(i), name, item))
                if item.get("kind") == "deduction":
                    total += float(item.get("amount") or 0)
        return lines, total

    def data_employees(self):
        return self.employees

    def settled_list(self):
        if os.path.exists(SETTLED_FILE):
            try:
                with open(SETTLED_FILE, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def settle(self, idx):
        """تصفية عامل: اسمه ينتقل إلى خانة التصفية، ورقمه يبقى فارغاً
        متاحاً لإعطائه لعامل آخر."""
        emp = self.employees[idx]
        name = emp.get("name", "").strip()
        if not name:
            return None
        record = {"name": name, "number": emp_number(idx),
                  "date": datetime.date.today().isoformat(),
                  "period": period_key(self.year, self.month),
                  "days": dict(emp.get("days", {})),
                  "night_exceptions": dict(
                      emp.get("night_exceptions", {})),
                  "day_schedules": dict(emp.get("day_schedules", {})),
                  "shift_absences": json.loads(json.dumps(
                      emp.get("shift_absences", {}))),
                  "violations": json.loads(json.dumps(
                      violations_of(emp))),
                  "notes": json.loads(json.dumps(
                      emp.get("notes") or [])),
                  "corrections": dict(emp.get("corrections", {})),
                  "leaves": json.loads(json.dumps(
                      leave_records(emp)))}
        settled = self.settled_list()
        settled.append(record)
        _atomic_write_json(SETTLED_FILE, settled, indent=2)
        emp["name"] = ""
        emp["off"] = ""
        emp["days"] = {str(d): "" for d in period_days(self.year, self.month)}
        emp["night_exceptions"] = {}
        emp["day_schedules"] = {}
        emp.pop("shift_absences", None)
        emp.pop("violations", None)
        emp.pop("notes", None)
        emp["corrections"] = {}
        emp.pop("leaves", None)
        emp.pop("leave_days", None)
        self.clear_shift(idx)
        self.save()
        self.clear_worker_forward(name)
        self.log("تصفية رقم %d — %s" % (emp_number(idx), name))
        return record

    def compact(self):
        """ضغط الخانات الفارغة: العمال يصعدون بأرقام متسلسلة من 1001،
        والفارغ كله في الأسفل. التحضير والشفتات تنتقل مع العامل."""
        named = [(i, e) for i, e in enumerate(self.employees)
                 if e.get("name", "").strip()]
        empty = [e for e in self.employees
                 if not e.get("name", "").strip()]
        mapping = self.shifts_map()
        new_mapping = {k: copy.deepcopy(v) for k, v in mapping.items()
                       if k.startswith("_")}
        remap_all = {str(emp_number(old)): str(emp_number(new))
                     for new, (old, _e) in enumerate(named)}
        for key in ("_assigned_by", "_no_shift_notified",
                    "_pending_shift"):
            meta = new_mapping.get(key)
            if isinstance(meta, dict):
                new_mapping[key] = {remap_all[k]: v
                                    for k, v in meta.items()
                                    if k in remap_all}
        alerts = mapping.get("_absent_alerts")
        if isinstance(alerts, dict):
            remap = {str(emp_number(old)): str(emp_number(new))
                     for new, (old, _e) in enumerate(named)}
            new_alerts = {}
            for key, entry in alerts.items():
                if not isinstance(entry, dict):
                    continue
                workers = {}
                for num, info in (entry.get("workers") or {}).items():
                    if num in remap:
                        workers[remap[num]] = info
                new_alerts[key] = dict(entry, workers=workers)
            new_mapping["_absent_alerts"] = new_alerts
        for new_idx, (old_idx, _e) in enumerate(named):
            value = mapping.get(str(emp_number(old_idx)))
            if self.valid_shift(value):
                new_mapping[str(emp_number(new_idx))] = int(value)
        _atomic_write_json(SHIFTS_FILE, new_mapping, indent=2)
        self._shifts_cache = new_mapping
        self._shifts_stamp = self._stamp(SHIFTS_FILE)
        self._shifts_baseline = copy.deepcopy(new_mapping)
        self.employees = [e for _i, e in named] + empty
        self.apply_shifts()
        self.save()
        self.log("ترتيب العمال وضغط الخانات الفارغة: %d عاملاً"
                 % len(named))
        return len(named)

    def removed_list(self):
        if os.path.exists(REMOVED_FILE):
            try:
                with open(REMOVED_FILE, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save_removed(self, removed):
        _atomic_write_json(REMOVED_FILE, removed, indent=2)

    def remove_worker(self, idx, source="البرنامج"):
        """إزالة عامل من الكشف إلى قائمة المزالين حتى إرجاعه."""
        emp = self.employees[idx]
        name = emp.get("name", "").strip()
        if not name:
            return None
        record = {"name": name, "number": emp_number(idx),
                  "date": datetime.date.today().isoformat(),
                  "period": period_key(self.year, self.month),
                  "off": emp.get("off", ""),
                  "shifts": self.shift_of(idx),
                  "shift_assigned_by": self.shift_assigned_by(idx),
                  "days": dict(emp.get("days", {})),
                  "times": dict(emp.get("times", {})),
                  "punches": dict(emp.get("punches", {})),
                  "punch_by": copy.deepcopy(emp.get("punch_by", {})),
                  "punch_edited": copy.deepcopy(
                      emp.get("punch_edited", {})),
                  "exit_reason_by": dict(
                      emp.get("exit_reason_by", {})),
                  "night_exceptions": dict(
                      emp.get("night_exceptions", {})),
                  "day_schedules": dict(emp.get("day_schedules", {})),
                  "shift_absences": json.loads(json.dumps(
                      emp.get("shift_absences", {}))),
                  "violations": json.loads(json.dumps(
                      violations_of(emp))),
                  "notes": json.loads(json.dumps(
                      emp.get("notes") or [])),
                  "corrections": dict(emp.get("corrections", {})),
                  "leaves": json.loads(json.dumps(
                      leave_records(emp)))}
        removed = self.removed_list()
        removed.append(record)
        self._save_removed(removed)
        emp["name"] = ""
        emp["off"] = ""
        emp["days"] = {str(d): "" for d in period_days(self.year, self.month)}
        emp["times"] = {}
        emp["punches"] = {}
        emp.pop("punch_by", None)
        emp.pop("punch_edited", None)
        emp.pop("exit_reason_by", None)
        emp["night_exceptions"] = {}
        emp["day_schedules"] = {}
        emp.pop("shift_absences", None)
        emp.pop("violations", None)
        emp.pop("notes", None)
        emp["corrections"] = {}
        emp.pop("leaves", None)
        emp.pop("leave_days", None)
        self.clear_shift(idx)
        self.save()
        self.clear_worker_forward(name)
        self.log("إزالة من الكشف رقم %d — %s" % (emp_number(idx), name),
                 source=source)
        return record

    def restore_worker(self, pos):
        """إرجاع عامل مزال إلى الكشف: رقمه القديم إن كان فارغاً،
        وإلا أول رقم فارغ، بتحضيره المحفوظ إن كان الشهر نفسه."""
        removed = self.removed_list()
        if not (0 <= pos < len(removed)):
            return None
        record = removed[pos]
        idx = int(record.get("number", NUMBER_BASE)) - NUMBER_BASE
        if not (0 <= idx < len(self.employees)) or self.employees[
                idx].get("name", "").strip():
            idx = self.first_empty()
        if idx is None:
            return None
        emp = self.employees[idx]
        self.clear_shift(idx)
        emp["name"] = record.get("name", "")
        emp["off"] = record.get("off", "")
        emp["shifts"] = record.get("shifts") or 1
        if record.get("period") == period_key(self.year, self.month):
            emp["days"] = dict(record.get("days", {}))
            emp["times"] = dict(record.get("times", {}))
            emp["punches"] = dict(record.get("punches", {}))
            emp["punch_by"] = copy.deepcopy(record.get("punch_by", {}))
            emp["punch_edited"] = copy.deepcopy(
                record.get("punch_edited", {}))
            emp["exit_reason_by"] = dict(
                record.get("exit_reason_by", {}))
            emp["night_exceptions"] = dict(
                record.get("night_exceptions", {}))
            emp["day_schedules"] = dict(record.get("day_schedules", {}))
            emp["shift_absences"] = json.loads(json.dumps(
                record.get("shift_absences", {})))
            emp["violations"] = json.loads(json.dumps(
                record.get("violations") or []))
            emp["notes"] = json.loads(json.dumps(
                record.get("notes") or []))
            emp["corrections"] = dict(record.get("corrections", {}))
            emp["leaves"] = json.loads(json.dumps(
                record.get("leaves") or []))
            self._apply_leaves_emp(emp, self.year, self.month)
        else:
            emp["days"] = {str(d): "" for d in period_days(
                self.year, self.month)}
            emp["times"] = {}
            emp["punches"] = {}
            emp.pop("punch_by", None)
            emp.pop("punch_edited", None)
            emp.pop("exit_reason_by", None)
            emp["night_exceptions"] = {}
            emp["day_schedules"] = {}
            emp.pop("shift_absences", None)
            emp.pop("violations", None)
            emp.pop("notes", None)
            emp["corrections"] = {}
            emp["leaves"] = json.loads(json.dumps(
                record.get("leaves") or []))
            self._apply_leaves_emp(emp, self.year, self.month)
        removed.pop(pos)
        self._save_removed(removed)
        self.save()
        if self.valid_shift(record.get("shifts")):
            self.set_shifts(idx, record["shifts"],
                            by=record.get("shift_assigned_by") or None)
        self.propagate_worker_forward(emp["name"], idx)
        self.log("إرجاع إلى الكشف رقم %d — %s"
                 % (emp_number(idx), emp["name"]))
        return emp_number(idx)

    def assign(self, idx, name):
        """إعطاء رقم فارغ لعامل جديد بلا شفت حتى يُعيَّن له."""
        self.clear_shift(idx)
        emp = self.employees[idx]
        emp["name"] = name.strip()
        emp["off"] = ""
        emp["days"] = {str(d): "" for d in period_days(self.year, self.month)}
        emp["times"] = {}
        emp["punches"] = {}
        emp.pop("punch_by", None)
        emp.pop("punch_edited", None)
        emp.pop("exit_reason_by", None)
        emp["night_exceptions"] = {}
        emp["day_schedules"] = {}
        emp.pop("shift_absences", None)
        emp.pop("violations", None)
        emp.pop("notes", None)
        emp["corrections"] = {}
        emp.pop("leaves", None)
        emp.pop("leave_days", None)
        self.save()
        self.propagate_worker_forward(emp["name"], idx)
        self.log("إضافة عامل على رقم %d — %s" % (emp_number(idx), emp["name"]))
        return emp

    def delete_name(self, idx):
        name = self.employees[idx].get("name", "")
        self.employees[idx]["name"] = ""
        self.employees[idx]["off"] = ""
        self.employees[idx]["days"] = {
            str(d): "" for d in period_days(self.year, self.month)}
        self.employees[idx]["night_exceptions"] = {}
        self.employees[idx]["day_schedules"] = {}
        self.employees[idx].pop("shift_absences", None)
        self.employees[idx].pop("violations", None)
        self.employees[idx].pop("notes", None)
        self.employees[idx]["corrections"] = {}
        self.employees[idx].pop("leaves", None)
        self.employees[idx].pop("leave_days", None)
        self.clear_shift(idx)
        self.save()
        self.clear_worker_forward(name)
        self.log("حذف اسم رقم %d — %s" % (emp_number(idx), name))

    def rename(self, idx, name):
        old = self.employees[idx].get("name", "")
        new_name = name.strip()
        self.employees[idx]["name"] = new_name
        if self.no_shift_notified(idx, old.strip()):
            self.mark_no_shift_notified(idx, new_name)
        self.save()
        # الاسم الجديد في الشهور التالية بنفس الرقم مكان الاسم
        # القديم، وإلا ظن إصلاح الظهور أنه عامل جديد فأضافه
        # برقم آخر وبقي القديم (تكرار 1025/1002 يوم 28/12)
        if old.strip() and new_name and old.strip() != new_name:
            data, _fp = self._read_fresh()
            periods = self._sheet2(data).get("periods", {})
            from_key = period_key(self.year, self.month)
            changed = 0
            for key in sorted(periods):
                if key <= from_key:
                    continue
                emps = periods[key].get("employees", [])
                if idx < len(emps) and emps[idx].get(
                        "name", "").strip() == old.strip():
                    emps[idx]["name"] = new_name
                    changed += 1
            if changed:
                _atomic_write_json(DATA_FILE, data)
                self._remember_good(data)
                self._file_cache = data
                self._file_stamp = self._stamp(DATA_FILE)
                self._loaded_fingerprint = self._fingerprint(DATA_FILE)
        self.log("تعديل اسم رقم %d: %s ← %s"
                 % (emp_number(idx), old, new_name))

    def swap(self, idx, other):
        """تحريك عامل: يتبادل مكانه ورقمه مع خانة أخرى."""
        if 0 <= idx < len(self.employees) and 0 <= other < len(self.employees):
            name = self.employees[idx].get("name", "")
            self.employees[idx], self.employees[other] = (
                self.employees[other], self.employees[idx])
            mapping = self.shifts_map()
            a, b = str(emp_number(idx)), str(emp_number(other))
            for meta_key in (None, "_assigned_by", "_no_shift_notified"):
                store = mapping if meta_key is None else mapping.get(meta_key)
                if not isinstance(store, dict):
                    continue
                va, vb = store.get(a), store.get(b)
                if vb is None:
                    store.pop(a, None)
                else:
                    store[a] = vb
                if va is None:
                    store.pop(b, None)
                else:
                    store[b] = va
            alerts = mapping.get("_absent_alerts")
            if isinstance(alerts, dict):
                for entry in alerts.values():
                    workers = (entry.get("workers")
                               if isinstance(entry, dict) else None)
                    if isinstance(workers, dict):
                        va, vb = workers.get(a), workers.get(b)
                        if vb is None:
                            workers.pop(a, None)
                        else:
                            workers[a] = vb
                        if va is None:
                            workers.pop(b, None)
                        else:
                            workers[b] = va
            self._save_shifts_map(mapping)
            self.apply_shifts()
            self.save()
            self.log("تحريك %s من رقم %d إلى رقم %d"
                     % (name, emp_number(idx), emp_number(other)))
            return True
        return False

    def first_empty(self):
        for i, emp in enumerate(self.employees):
            if not emp.get("name", "").strip():
                return i
        return None

    def night_exception(self, idx, day):
        return night_exception_of(self.employees[idx], day)

    def day_schedule(self, idx, day):
        return day_schedule_of(self.employees[idx], day)

    @staticmethod
    def _period_of_date(date):
        if date.day >= 26:
            return date.year, date.month
        if date.month == 1:
            return date.year - 1, 12
        return date.year, date.month - 1

    def _apply_leaves_emp(self, emp, year, month):
        """ملء أيام الإجازة في فترة: حالة «إجازة» وleave_days،
        ولا دهس لحضور فعلي مسجل (يُلغى يومه من الإجازة)،
        ومسح حالة إجازة لم تعد مشمولة بعد إنهاء مبكر."""
        records = leave_records(emp)
        if records:
            emp["leaves"] = records
        else:
            emp.pop("leaves", None)
        leave_days = {}
        for day in period_days(year, month):
            date = period_date(year, month, day)
            iso = date.isoformat()
            covering = next(
                (r for r in records
                 if r["from"] <= iso <= r["to"]
                 and iso not in r["cancelled"]), None)
            status = emp.setdefault("days", {}).get(str(day), "")
            punches = (emp.get("punches") or {}).get(str(day), {})
            actual = (any(punches.get(k) for k in
                          ("in1", "out1", "in2", "out2"))
                      or status in ("حاضر", "نصف دوام", "تأخير"))
            if covering and actual:
                if iso not in covering["cancelled"]:
                    covering["cancelled"].append(iso)
                covering = None
            if covering:
                leave_days[str(day)] = {
                    "from": covering["from"], "to": covering["to"],
                    "type": covering["type"], "by": covering["by"]}
                emp["days"][str(day)] = "إجازة"
                emp.setdefault("marked_by", {})[str(day)] = \
                    covering["by"] or "البرنامج"
                emp.setdefault("times", {}).pop(str(day), None)
            elif status == "إجازة":
                emp["days"][str(day)] = ""
                emp.setdefault("marked_by", {}).pop(str(day), None)
                emp.setdefault("times", {}).pop(str(day), None)
        if leave_days:
            emp["leave_days"] = leave_days
        else:
            emp.pop("leave_days", None)
        if records:
            emp["leaves"] = records
        return leave_days

    def _write_data_file(self, data):
        with _FILE_LOCK:
            self._write_data_file_locked(data)

    def _write_data_file_locked(self, data):
        _atomic_write_json(DATA_FILE, data)
        self._remember_good(data)
        self._file_cache = data
        self._file_stamp = self._stamp(DATA_FILE)
        self._loaded_fingerprint = self._fingerprint(DATA_FILE)
        # الفترة الحالية من النسخة المكتوبة نفسها حتى لا تبقى
        # اللوحة على خانات قديمة بعد مزامنة إجازة عبر الفترات
        period = self._sheet2(data).get("periods", {}).get(
            period_key(self.year, self.month))
        if period is not None:
            self.employees = period["employees"]
            self.apply_shifts()
            self._set_baseline()
        try:
            shutil.copy(DATA_FILE, os.path.join(
                script_dir(), "kashf_data_backup.json"))
        except Exception:
            pass

    def _sync_leave_all_periods(self, name, mutate):
        """تطبيق تعديل إجازة على سجل العامل بالاسم في كل الفترات
        الموجودة، وإنشاء الفترات المغطاة إن لزم، ثم الكتابة.
        mutate(emp, year, month) يعدّل leaves ثم يُملأ leave_days."""
        data, _fp = self._read_fresh()
        sheet2 = self._sheet2(data)
        periods = sheet2.setdefault("periods", {})
        for key in list(periods):
            year, month = periods[key].get("year"), periods[key].get(
                "month")
            if not year or not month:
                continue
            self._ensure_period_in(sheet2, int(year), int(month))
        cancelled_union = set()
        for key, period in periods.items():
            year, month = int(period["year"]), int(period["month"])
            for emp in period.get("employees", []):
                if emp.get("name", "").strip() == name:
                    mutate(emp, year, month)
                    self._apply_leaves_emp(emp, year, month)
                    for record in leave_records(emp):
                        cancelled_union.update(record["cancelled"])
        for period in periods.values():
            for emp in period.get("employees", []):
                if emp.get("name", "").strip() == name:
                    for record in emp.get("leaves") or []:
                        record["cancelled"] = sorted(cancelled_union)
        self._write_data_file(data)
        return cancelled_union

    def set_leave(self, idx, from_text, to_text, leave_type,
                  by="", source="البرنامج"):
        """ضبط إجازة عامل من تاريخ إلى تاريخ: تُملأ أيامها في
        الكشفين إن امتدت عبر شهرين، ولا إشعارات فيها، ويعود
        لشفته الأصلي بعد تاريخها وحده. يرجع السجل أو None."""
        start = parse_leave_date(from_text)
        end = parse_leave_date(to_text)
        emp = self.employees[idx]
        name = emp.get("name", "").strip()
        if (not start or not end or end < start or not name
                or leave_type not in LEAVE_TYPES):
            return None
        record = {"from": start.isoformat(), "to": end.isoformat(),
                  "type": leave_type, "by": by or "", "cancelled": []}

        def mutate(target, _year, _month):
            kept = [r for r in leave_records(target)
                    if r["to"] < record["from"]
                    or r["from"] > record["to"]]
            kept.append(json.loads(json.dumps(record)))
            target["leaves"] = kept

        on_save, self.on_save = self.on_save, None
        try:
            mutate(emp, self.year, self.month)
            self._apply_leaves_emp(emp, self.year, self.month)
            self.save()
            # إنشاء الفترات المغطاة قبل المزامنة حتى تُملأ كلها
            data = self._read_file()
            sheet2 = self._sheet2(data)
            date = start
            while date <= end:
                self._ensure_period_in(
                    sheet2, *self._period_of_date(date))
                date += datetime.timedelta(days=1)
            self._write_data_file(data)
            cancelled = self._sync_leave_all_periods(name, mutate)
            for current in emp.get("leaves") or []:
                current["cancelled"] = sorted(cancelled)
        finally:
            self.on_save = on_save
        if self.on_save:
            try:
                self.on_save()
            except Exception:
                pass
        self.log("إجازة رقم %d — %s: %s"
                 % (emp_number(idx), name,
                    leave_text(record, with_by=True)), source=source)
        return record

    def end_leave(self, idx, return_text, source="البرنامج"):
        """إنهاء الإجازة: العامل عاد في تاريخ العودة، فآخر يوم
        إجازة قبله، وتُمسح الأيام بعده من الكشفين. تاريخ العودة
        في اليوم التالي لنهاية الإجازة مقبول أيضاً: الإجازة
        منتهية بنهاية يومها الأخير ويوم العودة دوام عادي،
        فتبقى أيام الإجازة كما هي. قبل بدايتها أو بعد نهايتها
        بأكثر من يوم مرفوض. يرجع السجل أو None."""
        return_date = parse_leave_date(return_text)
        emp = self.employees[idx]
        name = emp.get("name", "").strip()
        if not return_date or not name:
            return None
        candidates = [
            r for r in leave_records(emp)
            if r["from"] <= return_date.isoformat()
            <= (parse_leave_date(r["to"])
                + datetime.timedelta(days=1)).isoformat()
            and not (r.get("ended_early")
                     and r["ended_early"] <= return_date.isoformat())]
        if not candidates:
            return None
        target = sorted(candidates, key=lambda r: r["from"])[0]
        new_to = return_date - datetime.timedelta(days=1)

        def mutate(emp2, _year, _month):
            kept = []
            for record in leave_records(emp2):
                if (record["from"] == target["from"]
                        and record["type"] == target["type"]):
                    if new_to.isoformat() >= record["from"]:
                        record = dict(
                            record, to=new_to.isoformat(),
                            ended_early=return_date.isoformat())
                        kept.append(record)
                else:
                    kept.append(record)
            emp2["leaves"] = kept

        on_save, self.on_save = self.on_save, None
        try:
            mutate(emp, self.year, self.month)
            self._apply_leaves_emp(emp, self.year, self.month)
            self.save()
            cancelled = self._sync_leave_all_periods(name, mutate)
            for current in emp.get("leaves") or []:
                current["cancelled"] = sorted(cancelled)
        finally:
            self.on_save = on_save
        if self.on_save:
            try:
                self.on_save()
            except Exception:
                pass
        self.log("إنهاء إجازة رقم %d — %s: عاد %d/%d/%d، وكانت %s"
                 % (emp_number(idx), name, return_date.day,
                    return_date.month, return_date.year,
                    leave_text(target, with_by=True)), source=source)
        return target

    def _cancel_leave_day(self, idx, day, source="البرنامج"):
        """حضر العامل أثناء إجازته: تُلغى إجازة هذا اليوم فقط
        ويُسجل حضوره، وباقي أيام الإجازة كما هي. يرجع نص
        الإجازة الملغاة يومها أو "" إن لم يكن في إجازة."""
        emp = self.employees[idx]
        leave = leave_of(emp, day)
        if not leave:
            return ""
        date = period_date(self.year, self.month, int(day))
        iso = date.isoformat()
        name = emp.get("name", "").strip()

        def mutate(target, _year, _month):
            records = leave_records(target)
            for record in records:
                if (record["from"] <= iso <= record["to"]
                        and iso not in record["cancelled"]):
                    record["cancelled"].append(iso)
            target["leaves"] = records

        mutate(emp, self.year, self.month)
        (emp.get("leave_days") or {}).pop(str(day), None)
        if not emp.get("leave_days"):
            emp.pop("leave_days", None)
        try:
            self._sync_leave_all_periods(name, mutate)
        except Exception:
            pass
        self.log("حضر أثناء إجازته رقم %d — %s — يوم %d (%d/%d): "
                 "أُلغيت إجازة هذا اليوم فقط، وكانت %s"
                 % (emp_number(idx), name, int(day), self.month,
                    self.year, leave_text(leave, with_by=True)),
                 source=source)
        return leave_text(leave, with_by=True)

    def _is_friday(self, day):
        date = period_date(self.year, self.month, int(day))
        return date.weekday() == 4

    def effective_periods(self, emp, day):
        """فترات دوام اليوم الفعلية [(بداية, نهاية)] بالدقائق:
        الاستثناء (ليلي/دوام اليوم) يقدَّم على الشفت الأصلي
        والجمعة ذلك اليوم فقط، وغداً يرجع الأصلي."""
        exc = night_exception_of(emp, day)
        if exc:
            return [(_time_min(exc["start"]), 24 * 60)]
        sched = day_schedule_of(emp, day)
        if sched:
            if sched["type"] == "two":
                return [(9 * 60, 12 * 60), (16 * 60, 24 * 60)]
            if sched["type"] == "shift":
                live = self.shift_def(sched["shift"])
                if live:
                    return [tuple(p) for p in live["periods"]]
                return [tuple(p) for p in sched["periods"]]
            return [(_time_min(sched["start"]),
                     _time_min(sched["end"]))]
        if self._is_friday(day):
            return [(14 * 60, 24 * 60)]
        shifts = emp.get("shifts")
        if not self.valid_shift(shifts):
            # الحفظ يزيل مفتاح shifts من نسخة القرص، فالشفت
            # الحقيقي في ملف الشفتات برقم العامل
            idx = next((i for i, e in enumerate(self.employees)
                        if e is emp), None)
            shifts = self.shift_of(idx) if idx is not None else 1
        return self.shift_periods_of(shifts or 1)

    def day_shift_label(self, idx, day):
        """اسم دوام اليوم للتقارير: الاستثناء إن وجد وإلا الأصلي."""
        emp = self.employees[idx]
        exc = night_exception_of(emp, day)
        if exc:
            return "🌙 عمل ليلاً، دوامه %s" % arabic_clock(exc["start"])
        sched = day_schedule_of(emp, day)
        if sched:
            return day_schedule_short(sched)
        return self.shift_label(idx)

    def periods_label(self, emp, day):
        """دوام اليوم الفعلي نصاً للتنبيهات: «شفتان 9:00 صباحاً–
        12:00 ظهراً و4:00 عصراً–12:00 ليلاً» ونحوها، والاستثناء
        والجمعة باسمهما حتى لا يلتبس سبب التنبيه على المشرف."""
        periods = self.effective_periods(emp, day)
        spans = " و".join(
            "%s–%s" % (shift_clock(s), shift_clock(e))
            for s, e in periods)
        if night_exception_of(emp, day):
            return "عمل ليلاً %s" % spans
        sched = day_schedule_of(emp, day)
        if sched:
            return "دوام اليوم الاستثنائي %s" % spans
        if self._is_friday(day):
            return "الجمعة %s" % spans
        idx = next((i for i, e in enumerate(self.employees)
                    if e is emp), None)
        return "%s %s" % (self.shift_label(idx)
                          if idx is not None else "شفت", spans)

    def off_shift_info(self, idx, day, time_text):
        """هل دخول بهذا الوقت «في غير دوامه»؟ بتعريف المستخدم:
        قبل بداية فترته بساعة أو أقل عادي، وداخل فترته عادي
        متأخراً كان أو لا، والمشكلة بعد خروجه وانتهاء دوامه ثم
        تحضيره، أو قبل فترته بأكثر من ساعة. يرجع dict للتنبيه
        أو None إن كان عادياً. دوام اليوم الاستثنائي والليلي
        والجمعة على فتراتها الفعلية فلا تنبيه كاذب."""
        emp = self.employees[idx]
        parsed = parse_clock_time(time_text)
        if not parsed:
            return None
        minutes = _time_min(parsed)
        periods = self.effective_periods(emp, day)
        for start, end in periods:
            if start - 60 <= minutes <= end or (end > 1440 and
                    start - 60 <= minutes + 1440 <= end):
                return None
        return {"number": emp_number(idx),
                "name": emp.get("name", "").strip(),
                "day": int(day), "time": parsed,
                "periods": [list(p) for p in periods],
                "shift_label": self.periods_label(emp, day)}

    def off_shift_entries(self, idx, day):
        """دخولات اليوم المسجلة الشاذة [{slot, time, by}] بتعريف
        off_shift_info نفسه، فتختفي من الخانة واللون الأحمر
        متى صُحّح الوقت أو أُلغي الدخول."""
        emp = self.employees[idx]
        punches = emp.get("punches", {}).get(str(day), {})
        out = []
        for slot in ("in1", "in2"):
            text = punches.get(slot)
            if text and self.off_shift_info(idx, day, text):
                out.append({"slot": slot,
                            "time": parse_clock_time(text) or text,
                            "by": _supervisor_name(
                                punch_by_of(emp, day, slot))})
        return out

    @staticmethod
    def _punch_events(punches):
        """أحداث الدخول/الخروج المسجلة بترتيبها [(نوع, نص, دقائق)].
        خروج بعد منتصف الليل (قبل 6 فجراً بعد دخول نهاري) يُحسب
        بعد 24:00 حتى يبقى ترتيبه وحسابه صحيحين."""
        events = []
        for slot in ("in1", "out1", "in2", "out2"):
            text = (punches or {}).get(slot)
            parsed = parse_clock_time(text) if text else None
            if not parsed:
                continue
            minutes = _time_min(parsed)
            if (events and minutes < 6 * 60
                    and events[-1][2] >= 12 * 60):
                minutes += 24 * 60
            events.append(("in" if slot.startswith("in") else "out",
                           parsed, minutes))
        return events

    def _assign_events(self, events, periods):
        """توزيع الأحداث المسجلة على فترات الدوام الجديد.
        يرجع (خانات punches، تأخير كل فترة، مكتمل؟، داخل الآن؟،
        فترة كل حدث). فترتان: دخول أول من 1:00 ظهراً فصاعداً
        للشفت الثاني وحده فيبقى نصفاً، وقبله للشفت الأول
        (دخول 12:04 لعامل شفتين تأخيره 184 دقيقة كما كان).
        فترة واحدة: كل الدخول/الخروج محفوظ بترتيبه، والتأخير
        من أول دخول بعد البداية إن لم يكن داخلاً عندها."""
        slots = {}
        entry_periods = []
        event_periods = []
        late = {}
        entries = [e for e in events if e[0] == "in"]
        if len(periods) == 2:
            # دخول أول بعد منتصف الاستراحة للفترة الثانية وحدها؛
            # والقياسي يبقى حدّه 1 ظهراً كما كان تماماً
            threshold = min(13 * 60,
                            (periods[0][1] + periods[1][0]) // 2)
            first_period = 0
            if entries and entries[0][2] >= threshold:
                first_period = 1
            entry_index = 0
            open_period = None
            done_periods = set()
            for kind, text, minutes in events:
                if kind == "in":
                    period = min(first_period + entry_index, 1)
                    entry_index += 1
                    open_period = period
                    entry_periods.append(period)
                    slots["in%d" % (period + 1)] = text
                    start = periods[period][0]
                    at = minutes + 1440 if periods[period][1] > 1440 \
                        and minutes + 1440 <= periods[period][1] \
                        and minutes < start else minutes
                    late[period] = (at - start
                                    if at > start + 10 else 0)
                else:
                    period = open_period if open_period is not None \
                        else min(first_period, 1)
                    slots["out%d" % (period + 1)] = text
                    done_periods.add(period)
                    open_period = None
                event_periods.append(period)
            complete = done_periods == {0, 1} and len(entries) >= 2
            inside = bool(events and events[-1][0] == "in")
            return slots, late, complete, inside, event_periods
        start, _end = periods[0]
        in_count = out_count = 0
        for kind, text, minutes in events:
            if kind == "in":
                in_count += 1
                slots["in%d" % min(in_count, 2)] = text
                entry_periods.append(0)
            else:
                out_count += 1
                slots["out%d" % min(out_count, 2)] = text
            event_periods.append(0)
        # التأخير: داخلاً عند البداية فلا تأخير، وإن خرج قبلها
        # وعاد بعدها فمن عودته، وإن جاء بعدها فمن مجيئه
        late_minutes = 0
        inside_at_start = False
        state = False
        for kind, _text, minutes in events:
            if minutes <= start:
                state = kind == "in"
            else:
                break
        inside_at_start = state
        if entries and not inside_at_start:
            # دخول بعد منتصف الليل داخل فترة عابرة: يُحسب بوقته
            # بعد 24:00 فتأخيره من بداية الفترة لا يضيع
            norm = [m + 1440 if periods[0][1] > 1440
                    and m + 1440 <= periods[0][1]
                    and m < start else m
                    for _k, _t, m in entries]
            after = [m for m in norm if m > start]
            if after and after[0] > start + 10:
                late_minutes = after[0] - start
        if entries:
            late[0] = late_minutes
        complete = bool(entries and events and events[-1][0] == "out")
        inside = bool(events and events[-1][0] == "in")
        return slots, late, complete, inside, event_periods

    def _recalc_day(self, idx, day, source="البرنامج",
                    clear_if_no_events=False):
        """إعادة حساب اليوم على دوامه الفعلي الحالي مع الحفاظ
        على أوقات الدخول/الخروج المسجلة: التأخير بسماح
        10 دقائق، وقبل اكتمال الخروج نصف دوام وبعده حاضر كامل."""
        emp = self.employees[idx]
        day = int(day)
        punches = emp.setdefault("punches", {}).setdefault(str(day), {})
        events = self._punch_events(punches)
        status = emp.get("days", {}).get(str(day), "")
        if not events:
            if clear_if_no_events and status not in (
                    "سكليف", "إجازة", "إجازة أسبوعية"):
                emp.setdefault("days", {})[str(day)] = ""
                emp.setdefault("times", {}).pop(str(day), None)
                emp.setdefault("marked_by", {}).pop(str(day), None)
                emp["punches"][str(day)] = {}
                pop_punch_meta(emp, day)
                status = ""
            return {"status": status, "late_min": 0,
                    "complete": status == "حاضر", "inside": False,
                    "events": events}
        periods = self.effective_periods(emp, day)
        slots, late, complete, inside, event_periods = \
            self._assign_events(events, periods)
        # مشرف كل خانة يتبع حدثه إن انتقلت الخانة بإعادة التوزيع
        old_slots = [slot for slot in PUNCH_SLOTS
                     if parse_clock_time(punches.get(slot) or "")]
        old_by = {slot: punch_by_of(emp, day, slot)
                  for slot in old_slots}
        old_edited = {slot: punch_edited_of(emp, day, slot)
                      for slot in old_slots}
        counts = {"in": 0, "out": 0}
        new_by, new_edited = {}, {}
        for (kind, _text, _min), period, old_slot in zip(
                events, event_periods, old_slots):
            counts[kind] += 1
            new_slot = (kind + str(period + 1) if len(periods) == 2
                        else kind + str(min(counts[kind], 2)))
            if old_by.get(old_slot):
                new_by[new_slot] = old_by[old_slot]
            if old_edited.get(old_slot):
                new_edited[new_slot] = old_edited[old_slot]
        fresh = {k: v for k, v in punches.items()
                 if k not in ("in1", "out1", "in2", "out2",
                              "late1", "late1_min", "late2",
                              "late2_min")}
        fresh.update(slots)
        for period in (0, 1):
            if period in late:
                fresh["late%d" % (period + 1)] = bool(late[period])
                fresh["late%d_min" % (period + 1)] = late[period]
        emp["punches"][str(day)] = fresh
        pop_punch_meta(emp, day)
        for slot, source in new_by.items():
            if fresh.get(slot):
                set_punch_by(emp, day, slot, source)
        for slot, item in new_edited.items():
            if fresh.get(slot):
                set_punch_edited(emp, day, slot, item.get("by", ""),
                                 item.get("reason", ""),
                                 item.get("at", ""))
        if shift_absences_of(emp, day):
            complete = False  # حضر شفتاً وغاب الآخر: نصف لا كامل
        status = "حاضر" if complete else "نصف دوام"
        emp.setdefault("days", {})[str(day)] = status
        first_in = next((t for k, t, _m in events if k == "in"), "")
        if first_in:
            emp.setdefault("times", {})[str(day)] = first_in
        emp.setdefault("marked_by", {}).setdefault(str(day), source)
        return {"status": status,
                "late_min": sum(late.values()),
                "complete": complete, "inside": inside,
                "events": events}

    def set_day_schedule(self, idx, day, sched_type, by="",
                         source="البرنامج", start_text=None,
                         end_text=None, shift_id=None):
        """حفظ «دوام اليوم» لليوم فقط وإعادة حسابه فوراً إن كان
        دخل: دخوله باقٍ بلا إعادة تحضير، والتأخير والحالة
        نصف/حاضر على الدوام الجديد. يلغي العمل الليلي إن وجد.
        يرجع السجل المحفوظ أو None إن كان الوقت اليدوي خاطئاً."""
        if sched_type == "one":
            record = {"type": "one", "start": "12:00",
                      "end": "24:00", "by": by or ""}
        elif sched_type == "two":
            record = {"type": "two", "start": "09:00",
                      "end": "24:00", "by": by or ""}
        elif sched_type == "shift":
            d = self.shift_def(shift_id)
            if not d or d["archived"]:
                return None
            record = {"type": "shift", "shift": d["id"],
                      "name": d["name"], "periods": d["periods"],
                      "by": by or ""}
        elif sched_type == "manual":
            start = parse_day_time(start_text)
            end = parse_day_time(end_text, allow_24=True)
            if (not start or not end
                    or _time_min(start) >= _time_min(end)):
                return None
            record = {"type": "manual", "start": start, "end": end,
                      "by": by or ""}
        else:
            return None
        emp = self.employees[idx]
        (emp.get("night_exceptions") or {}).pop(str(day), None)
        if not emp.get("night_exceptions"):
            emp.pop("night_exceptions", None)
        schedules = emp.setdefault("day_schedules", {})
        if not isinstance(schedules, dict):
            schedules = emp["day_schedules"] = {}
        schedules[str(day)] = record
        result = self._recalc_day(idx, day, source=source,
                                  clear_if_no_events=True)
        self.save()
        self.log("%s رقم %d — %s — يوم %s (%d/%d)%s"
                 % (day_schedule_text(record, with_by=True),
                    emp_number(idx), emp.get("name", ""), day,
                    self.month, self.year,
                    " — حالته الآن %s" % result["status"]
                    if result["status"] else ""),
                 source=source)
        return record

    def set_night_exception(self, idx, day, end_text, by="",
                            source="البرنامج"):
        """حفظ استثناء عمل ليلي لليوم فقط: انتهى فجراً ودوامه بعد
        12 ساعة. شفته الأصلي لا يتغير لباقي الأيام، ويلغي دوام
        اليوم إن وجد. إن كان دخل أُعيد حسابه فوراً على موعده
        الجديد مع بقاء دخوله وخروجه المسجلين."""
        end = parse_night_end(end_text)
        if not end:
            return None
        emp = self.employees[idx]
        exc = {"end": end, "start": night_start_for(end), "by": by or ""}
        (emp.get("day_schedules") or {}).pop(str(day), None)
        if not emp.get("day_schedules"):
            emp.pop("day_schedules", None)
        exceptions = emp.setdefault("night_exceptions", {})
        if not isinstance(exceptions, dict):
            exceptions = emp["night_exceptions"] = {}
        exceptions[str(day)] = exc
        result = self._recalc_day(idx, day, source=source,
                                  clear_if_no_events=True)
        self.save()
        self.log("🌙 استثناء عمل ليلي رقم %d — %s — يوم %s (%d/%d): %s%s"
                 % (emp_number(idx), emp.get("name", ""), day,
                    self.month, self.year,
                    night_exception_text(exc, with_by=True),
                    " — حالته الآن %s" % result["status"]
                    if result["status"] else ""),
                 source=source)
        return exc

    def cancel_today_schedule(self, idx, day, source="البرنامج"):
        """إلغاء دوام اليوم (أياً كان نوعه) والرجوع للشفت الأصلي،
        قبل الدخول أو بعده: الدخول/الخروج المسجل باقٍ ويُعاد
        حساب تأخيره وحالته على الأصلي فوراً. يرجع نص الملغي
        أو "" إن لم يوجد استثناء."""
        emp = self.employees[idx]
        cancelled = today_exception_text(emp, day, with_by=True)
        if not cancelled:
            return ""
        (emp.get("night_exceptions") or {}).pop(str(day), None)
        if not emp.get("night_exceptions"):
            emp.pop("night_exceptions", None)
        (emp.get("day_schedules") or {}).pop(str(day), None)
        if not emp.get("day_schedules"):
            emp.pop("day_schedules", None)
        result = self._recalc_day(idx, day, source=source,
                                  clear_if_no_events=True)
        self.save()
        self.log("إلغاء دوام اليوم رقم %d — %s — يوم %s (%d/%d): "
                 "كان %s، ورجع لشفته الأصلي%s"
                 % (emp_number(idx), emp.get("name", ""), day,
                    self.month, self.year, cancelled,
                    " — حالته الآن %s" % result["status"]
                    if result["status"] else ""),
                 source=source)
        return cancelled

    def cancel_night_exception(self, idx, day, source="البرنامج"):
        """إلغاء الاستثناء الليلي والرجوع للأصلي ولو بعد الدخول،
        مع إعادة الحساب وبقاء الدخول المسجل."""
        if not night_exception_of(self.employees[idx], day):
            return False
        return bool(self.cancel_today_schedule(idx, day,
                                               source=source))

    def cancel_day_schedule(self, idx, day, source="البرنامج"):
        if not day_schedule_of(self.employees[idx], day):
            return False
        return bool(self.cancel_today_schedule(idx, day,
                                               source=source))

    def _prev_day_open(self, emp, day):
        """دخول أمس ما زال مفتوحاً بلا خروج؟ يرجع (يوم أمس،
        وقت الدخول) أو None."""
        days = period_days(self.year, self.month)
        day = int(day)
        if day not in days or days.index(day) == 0:
            return None
        prev = days[days.index(day) - 1]
        punches = emp.get("punches", {}).get(str(prev), {})
        events = self._punch_events(punches)
        if events and events[-1][0] == "in":
            return prev, events[-1][1]
        return None

    def _punch_available(self, emp, day, kind):
        """هل يوجد دخول/خروج متاح على دوام اليوم الفعلي؟"""
        punches = emp.get("punches", {}).get(str(day), {})
        events = self._punch_events(punches)
        periods = self.effective_periods(emp, day)
        _slots, _late, complete, inside, _ep = self._assign_events(
            events, periods)
        if kind == "out":
            return inside
        if inside:
            return False
        entries = sum(1 for e in events if e[0] == "in")
        if len(periods) == 2:
            return entries < 2
        if today_exception_of(emp, day):
            # دوام اليوم فترة واحدة: عودة ثانية بعد خروج مبكر
            # أو بعد خروج قبل بداية الدوام مقبولة
            return entries < 2
        return entries < 1

    def _correction_plan(self, idx, kind, day, actual):
        """يوم التسجيل الفعلي وعائق التصحيح إن وجد.
        خروج بعد منتصف الليل يُسجل على يوم دخوله لا اليوم الجديد،
        والمنع يتبع دوام اليوم المختار لا الشفت الأصلي."""
        emp = self.employees[idx]
        day = int(day)
        days = period_days(self.year, self.month)

        def has_open(emp_, d):
            punches = emp_.get("punches", {}).get(str(d), {})
            events = self._punch_events(punches)
            return bool(events and events[-1][0] == "in")

        target = day
        if (kind == "out" and int(actual[:2]) < 6
                and not has_open(emp, day) and day in days
                and days.index(day) > 0
                and has_open(emp, days[days.index(day) - 1])):
            target = days[days.index(day) - 1]
        self.apply_shifts()
        punches = emp.get("punches", {}).get(str(target), {})
        if kind == "in":
            if not self._punch_available(emp, target, "in"):
                return target, ("دخول هذا العامل مسجل من قبل في هذا "
                                "اليوم، فلا يُصحح دخول مكرر.")
            return target, None
        if has_open(emp, target):
            return target, None
        if punches.get("in1") or punches.get("in2"):
            return target, ("خروج هذا العامل مسجل من قبل في هذا "
                            "اليوم، فلا يُصحح خروج مكرر.")
        return target, ("لا يوجد دخول مسجل لهذا العامل في هذا اليوم، "
                        "فلا يمكن تصحيح خروج بلا دخول.")


    def correct_punch(self, idx, kind, day, actual_text, by="",
                      reason="", corrected_at=None, source="البرنامج",
                      today=None):
        """«نسيت تحضيره»: تسجيل دخول/خروج منسي بوقته الفعلي لا وقت
        التصحيح، بمنطق punch نفسه (تأخير/نصف/حاضر/شفتات/استثناء
        ليلي)، وحفظ التصحيح في corrections داخل سجل العامل."""
        actual = parse_clock_time(actual_text)
        if not actual:
            return {"ok": False,
                    "error": "الوقت غير صحيح، اكتبه بالساعة والدقائق "
                             "مثل 9:05 أو ٩:٠٥ أو 18:10."}
        corrected = (parse_clock_time(corrected_at) if corrected_at
                     else datetime.datetime.now().strftime("%H:%M"))
        if not corrected:
            corrected = datetime.datetime.now().strftime("%H:%M")
        today = today or datetime.date.today()
        emp = self.employees[idx]
        if not emp.get("name", "").strip():
            return {"ok": False, "error": "لا يوجد عامل في هذه الخانة."}
        day = int(day)
        # خروج بعد منتصف الليل عن دوام يوم 25 والكشف على الشهر
        # الجديد: يُسجل في كشف الشهر الماضي على يوم دخوله
        if (kind == "out" and int(actual[:2]) < 6 and day == 26):
            punches = emp.get("punches", {}).get("26", {})
            if not ((punches.get("in1") and not punches.get("out1"))
                    or (punches.get("in2")
                        and not punches.get("out2"))):
                name = emp.get("name", "")
                cur_year, cur_month = self.year, self.month
                prev_month = cur_month - 1 or 12
                prev_year = cur_year - (1 if cur_month == 1 else 0)
                self.switch(prev_year, prev_month)
                try:
                    prev_idx = next(
                        (i for i, e in enumerate(self.employees)
                         if e.get("name", "") == name), None)
                    if prev_idx is not None:
                        prev_punches = self.employees[prev_idx].get(
                            "punches", {}).get("25", {})
                        if ((prev_punches.get("in1")
                                and not prev_punches.get("out1"))
                                or (prev_punches.get("in2")
                                    and not prev_punches.get("out2"))):
                            return self.correct_punch(
                                prev_idx, kind, 25, actual, by=by,
                                reason=reason, corrected_at=corrected,
                                source=source, today=today)
                finally:
                    self.switch(cur_year, cur_month)
        target, blocker = self._correction_plan(idx, kind, day, actual)
        # المستقبلي مرفوض: يوم سابق أي وقت فيه مقبول، واليوم لا
        # وقت بعد ساعة التصحيح، ويوم لم يأتِ بعد لا تصحيح فيه.
        # خروج بعد منتصف الليل المختار يومه الجديد وقته الفعلي
        # فجر اليوم المختار وإن سُجل على يوم دخوله أمس.
        effective = period_date(self.year, self.month, day)
        actual_min = int(actual[:2]) * 60 + int(actual[3:5])
        corrected_min = int(corrected[:2]) * 60 + int(corrected[3:5])
        if effective > today or (effective == today
                                 and actual_min > corrected_min):
            return {"ok": False, "future": True,
                    "error": "الوقت الفعلي في المستقبل، لم يُسجل شيء. "
                             "اكتب الوقت الذي حدث فيه فعلاً."}
        if blocker:
            return {"ok": False, "error": blocker}
        on_save = self.on_save
        self.on_save = None  # دفع سحابي واحد بعد اكتمال التصحيح
        try:
            label = self.punch(idx, kind, target, actual,
                               source=source)
        finally:
            self.on_save = on_save
        if label is None:
            return {"ok": False,
                    "error": "لا يوجد %s متاح لهذا العامل في هذا "
                             "اليوم، ولم يُسجل شيء."
                             % ("دخول" if kind == "in" else "خروج")}
        emp_now = self.employees[idx]
        punches_now = emp_now.get("punches", {}).get(str(target), {})
        edited_slots = [sl for sl in PUNCH_SLOTS
                        if sl.startswith(kind)
                        and punches_now.get(sl) == actual]
        edited_slot = edited_slots[0] if edited_slots else ""
        if edited_slot:
            set_punch_by(emp_now, target, edited_slot, source)
            set_punch_edited(emp_now, target, edited_slot, by or "",
                             reason or "", corrected)
        item = {"kind": kind, "actual": actual, "slot": edited_slot,
                "corrected_at": corrected, "by": by or "",
                "reason": reason or ""}
        emp = self.employees[idx]
        corrections = emp.setdefault("corrections", {})
        if not isinstance(corrections, dict):
            corrections = emp["corrections"] = {}
        items = corrections.setdefault(str(target), [])
        if not isinstance(items, list):
            items = corrections[str(target)] = []
        items.append(item)
        self.save()
        text = correction_text(emp_number(idx), emp.get("name", ""),
                               item)
        self.log("%s — يوم %d (%d/%d)"
                 % (text, target, self.month, self.year),
                 source=source)
        return {"ok": True, "label": label, "item": item,
                "day": target, "text": text,
                "status": emp.get("days", {}).get(str(target), "")}

    def expected_start(self, shifts, slot, day, emp=None):
        """بداية الدوام: شفت واحد 12 ظهراً، شفتان 9 صباحاً و4 عصراً،
        والجمعة للكل 2 ظهراً. السماح 10 دقائق بعد البداية.
        ودوام اليوم المختار (ليلي/شفت/يدوي) يقدَّم على الكل
        ذلك اليوم. بلا عامل يرجع الأصلي وحده (لكشف الجمعة)."""
        if emp is not None:
            periods = self.effective_periods(emp, day)
            index = 1 if slot == "in2" and len(periods) == 2 else 0
            start = periods[index][0]
            return "%02d:%02d" % (start // 60 % 24, start % 60)
        if self._is_friday(day):
            return "14:00"
        periods = self.shift_periods_of(shifts or 1)
        index = 1 if slot == "in2" and len(periods) == 2 else 0
        start = periods[index][0]
        return "%02d:%02d" % (start // 60 % 24, start % 60)

    def early_exit(self, idx, day, time_text):
        """خرج قبل انتهاء دوام اليوم الفعلي؟ نهاية فترته هي
        الحكم: خروج الشفت الأول لعامل الشفتين نهايته 12 ظهراً،
        والوقت اليدوي نهايته كما كُتبت، وقبل النهاية بـ10 دقائق
        فأكثر خروج مبكر يُسأل عن سببه كما هو."""
        emp = self.employees[idx]
        periods = self.effective_periods(emp, day)
        punches = emp.get("punches", {}).get(str(day), {})
        events = self._punch_events(punches)
        _slots, _late, _complete, _inside, event_periods = \
            self._assign_events(events, periods)
        period = 0
        for (kind, _text, _minutes), event_period in zip(
                events, event_periods):
            if kind == "out":
                period = event_period
        end = periods[min(period, len(periods) - 1)][1]
        now = _time_min(parse_clock_time(time_text) or time_text)
        if now is None:
            return False
        if now < 6 * 60 and end >= 12 * 60:
            now += 24 * 60  # خروج بعد منتصف الليل عن دوام أمس
        return now < end - 10

    def save_exit_reason(self, idx, day, reason, supervisor):
        emp = self.employees[idx]
        emp.setdefault("exit_reasons", {})[str(day)] = reason
        emp.setdefault("exit_reason_by", {})[str(day)] = \
            "البوت — %s" % supervisor
        self.save()
        self.log("سبب خروج مبكر رقم %d — %s يوم %d: %s"
                 % (emp_number(idx), emp.get("name", ""), day, reason),
                 source="البوت — %s" % supervisor)

    def exit_reject_reason(self, idx, day):
        """سبب رفض الخروج الحقيقي لهذا العامل بعينه، لا عبارة
        عامة: خرج أصلاً بوقته، أو خرج ظهراً ولا دخول ثانٍ له،
        أو لا دخول مسجل له اليوم (ليلي أو غيره). تدقيق 28/12:
        رفض 14 عاملاً بعبارة واحدة فظن المشرف أن الداخل رُفض."""
        emp = self.employees[idx]
        day = int(day)
        days = period_days(self.year, self.month)
        # خروج فجر اليوم عن دوام أمس: الحكم على أمس إن كان فيه
        # دخول، وإلا على اليوم نفسه
        check = day
        if day in days and days.index(day) > 0:
            prev = days[days.index(day) - 1]
            prev_p = emp.get("punches", {}).get(str(prev), {})
            today_p = emp.get("punches", {}).get(str(day), {})
            if ((prev_p.get("in1") or prev_p.get("in2")
                    or night_exception_of(emp, prev)
                    or day_schedule_of(emp, prev)) and not (
                    today_p.get("in1") or today_p.get("in2"))):
                check = prev
        punches = emp.get("punches", {}).get(str(check), {})
        in1, out1 = punches.get("in1"), punches.get("out1")
        in2, out2 = punches.get("in2"), punches.get("out2")
        if out2:
            return "خرج أصلاً الساعة %s، فهذا خروج مكرر" % arabic_clock(out2)
        if in2 and not out2:
            return "داخل من %s" % arabic_clock(in2)
        if in1 and out1 and not in2:
            periods = self.effective_periods(emp, check)
            if len(periods) == 2:
                return ("دخل صباحاً %s وخرج ظهراً %s، ولا دخول "
                        "ثانٍ مسجل له، فلا خروج له الآن؛ إن دخل "
                        "العصرية فصحّح دخوله بـ«نسيت تحضيره» ثم "
                        "خرّجه" % (arabic_clock(in1),
                                    arabic_clock(out1)))
            return "خرج أصلاً الساعة %s، فهذا خروج مكرر" % arabic_clock(out1)
        if in1 and not out1:
            return "داخل من %s" % arabic_clock(in1)
        exc = night_exception_of(emp, check)
        if exc:
            return ("دوامه ليلي يبدأ %s ولا دخول مسجل له اليوم، "
                    "فلا خروج بلا دخول" % arabic_clock(exc["start"]))
        if emp.get("days", {}).get(str(check)) in (
                "غائب", "سكليف", "إجازة", "إجازة أسبوعية"):
            return "محضّر %s اليوم، فلا خروج له" % emp["days"][str(check)]
        return "لا دخول مسجل له اليوم، فلا خروج بلا دخول"

    def entry_reject_reason(self, idx, day):
        """سبب رفض الدخول الحقيقي لهذا العامل بعينه: داخل أصلاً
        منذ كذا ولم يخرج ظهراً، أو خرج أصلاً، أو دوام ليلي بلا
        دخول بعد فات موعده، أو محضّر غائب/إجازة."""
        emp = self.employees[idx]
        day = int(day)
        prev_open = self._prev_day_open(emp, day)
        if prev_open:
            return ("داخل أصلاً منذ %s يوم %d ولم يخرج، فهذا "
                    "دخول فوق دخول؛ سجّل خروجه عن أمس أولاً"
                    % (arabic_clock(prev_open[1]), prev_open[0]))
        punches = emp.get("punches", {}).get(str(day), {})
        in1, out1 = punches.get("in1"), punches.get("out1")
        in2, out2 = punches.get("in2"), punches.get("out2")
        if in2 and not out2:
            return ("داخل أصلاً منذ %s ولم يخرج، فهذا دخول مكرر"
                    % arabic_clock(in2))
        if out2:
            return ("خرج أصلاً الساعة %s وأكمل دوامه، فلا دخول آخر"
                    % arabic_clock(out2))
        if in1 and not out1:
            periods = self.effective_periods(emp, day)
            if len(periods) == 2:
                return ("داخل أصلاً منذ %s ولم يخرج ظهراً، فلا دخول "
                        "ثانٍ له حتى يُسجل خروجه الظهر أولاً"
                        % arabic_clock(in1))
            return ("داخل أصلاً منذ %s ولم يخرج، فهذا دخول مكرر"
                    % arabic_clock(in1))
        if in1 and out1:
            return ("خرج أصلاً الساعة %s، فلا دخول آخر اليوم"
                    % arabic_clock(out1))
        status = emp.get("days", {}).get(str(day), "")
        if status in ("غائب", "سكليف", "إجازة", "إجازة أسبوعية"):
            return "محضّر %s اليوم، فلا دخول له" % status
        exc = night_exception_of(emp, day)
        if exc:
            return ("دوامه ليلي يبدأ %s ولا دخول مسجل له بعد"
                    % arabic_clock(exc["start"]))
        return "دخوله مسجل من قبل اليوم"

    def noon_return_candidate(self, idx, day, time_text):
        """شفتان داخل منذ الصباح بلا خروج ظهر، ومحاولة دخول
        بعد الظهر: يرجع وقت دخوله الصباحي أو None."""
        emp = self.employees[idx]
        punches = emp.get("punches", {}).get(str(int(day)), {})
        if not punches.get("in1") or punches.get("out1") or \
                punches.get("in2"):
            return None
        if night_exception_of(emp, int(day)):
            return None
        periods = self.effective_periods(emp, int(day))
        if len(periods) != 2:
            return None
        if _time_min(time_text) < periods[0][1]:
            return None
        return punches["in1"]

    def reject_reason(self, idx, kind, day):
        return (self.entry_reject_reason(idx, day) if kind == "in"
                else self.exit_reject_reason(idx, day))

    def log_rejection(self, idx, kind, day, reason, source):
        """الرفض يترك أثراً في السجل دائماً، فلا يختفي بصمت."""
        emp = self.employees[idx]
        self.log("رفض %s رقم %d — %s — يوم %s (%d/%d): %s"
                 % ("دخول" if kind == "in" else "خروج",
                    emp_number(idx), emp.get("name", ""), day,
                    self.month, self.year, reason), source=source)

    def punch_verified(self, idx, kind, day, time_text, source="البوت",
                       date=None):
        """دخول/خروج لا يُقال عنه تم إلا بعد حفظ مؤكد وقراءة
        تحقق من القرص تطابق العامل واليوم والوقت. يرجع dict:
        ok/label/day أو ok=False/reason، ويرفع SaveError عند
        فشل الحفظ بعد إعادة المحاولة مع تراجع الذاكرة لما على
        القرص حتى تنفع إعادة الإرسال."""
        day = int(day)
        emp_before = copy.deepcopy(self.employees[idx])
        log_before = copy.deepcopy(self._log_cache)
        log_baseline_before = copy.deepcopy(self._log_baseline)
        try:
            label = self.punch(idx, kind, day, time_text, source=source)
        except SaveError:
            self.employees[idx] = emp_before
            self._log_cache = log_before
            self._log_baseline = log_baseline_before
            raise
        if label is None:
            reason = self.reject_reason(idx, kind, day)
            self.log_rejection(idx, kind, day, reason, source)
            return {"ok": False, "reason": reason, "day": day}
        # يوم التسجيل الفعلي: خروج بعد منتصف الليل على أمس
        actual_day = day
        match = re.search(r"ليوم (\d+)", label)
        if match:
            actual_day = int(match.group(1))
        check_date = date
        if actual_day != day and date is not None:
            check_date = date - datetime.timedelta(days=1)
        if not self._batch_depth and not self.verify_on_disk(
                idx, actual_day, kind=kind, time_text=time_text,
                date=check_date):
            # الحفظ لم يصل القرص كما كُتب: محاولة أخيرة صريحة
            try:
                self.save()
            except SaveError:
                self.employees[idx] = emp_before
                self._log_cache = log_before
                self._log_baseline = log_baseline_before
                raise
            if not self.verify_on_disk(
                    idx, actual_day, kind=kind, time_text=time_text,
                    date=check_date):
                self.employees[idx] = emp_before
                self._log_cache = log_before
                self._log_baseline = log_baseline_before
                raise SaveError("قراءة التحقق لا تجد %s رقم %d يوم %d "
                                "الساعة %s على القرص"
                                % ("دخول" if kind == "in" else "خروج",
                                   emp_number(idx), actual_day,
                                   time_text))
        return {"ok": True, "label": label, "day": actual_day}

    def punch(self, idx, kind, day, time_text, source="البوت", _back=0):
        """دخول أو خروج بمنطق فترات دوام اليوم الفعلي: واحد/
        ليلي/يدوي فترة واحدة، وشفتان فترتان ودخول ثانٍ فقط
        بعد 1:00 ظهراً يبقى نصفاً. لا يكتمل حاضر إلا بالخروج."""
        self.apply_shifts()
        emp = self.employees[idx]
        day = int(day)
        time_text = parse_clock_time(time_text) or time_text
        punches = emp.setdefault("punches", {}).setdefault(str(day), {})
        if kind == "out" and not punches.get("in1") \
                and not punches.get("in2") and emp.get(
                "days", {}).get(str(day)) == "حاضر" and emp.get(
                "times", {}).get(str(day)):
            punches["in1"] = emp["times"][str(day)]
            set_punch_by(emp, day, "in1",
                         emp.get("marked_by", {}).get(str(day))
                         or source)
        ins_before = {k: punches.get(k) for k in ("in1", "in2")
                      if punches.get(k)}
        if kind == "in" and self._prev_day_open(emp, day):
            # دخول فوق دخول: ما زال داخلاً من أمس بلا خروج،
            # ولو دخل اليوم الجديد بعد منتصف الليل فلا دخول
            # جديد حتى يُسجل خروجه عن أمس أولاً (غلطة 31/12:
            # دخول جماعي 00:10 فوق دخول 30/12)
            return None
        if not self._punch_available(emp, day, kind):
            # خروج بعد منتصف الليل: دوامه انتهى 12 ودخل اليوم
            # الجديد، فيُسجل خروجه على يوم دخوله أمس
            # رجوع واحد فقط ليوم أمس، وفقط إن كان العامل داخلاً
            # فيه فعلاً: خروج مكرر بعد منتصف الليل كان يرجع
            # يوماً بعد يوم ويبدّل الشهور بلا نهاية فيتجمد
            # البرنامج ولا يرد البوت (عطل 00:32 يوم 28/12)
            if kind == "out" and _back == 0 and \
                    int(time_text[:2]) < 6:
                days = period_days(self.year, self.month)
                if day in days and days.index(day) > 0:
                    prev_day = days[days.index(day) - 1]
                    if self._punch_available(emp, prev_day, kind):
                        label = self.punch(idx, kind, prev_day,
                                           time_text, source=source,
                                           _back=1)
                        if label:
                            return label + " ليوم %d" % prev_day
                elif day == 26:
                    # أول يوم في الشهر الجديد وخروجه عن دوام يوم 25
                    # في الشهر الماضي: يُسجل في كشف الشهر الماضي
                    name = emp.get("name", "")
                    cur_year, cur_month = self.year, self.month
                    prev_month = cur_month - 1 or 12
                    prev_year = cur_year - (1 if cur_month == 1 else 0)
                    self.switch(prev_year, prev_month)
                    try:
                        prev_idx = next(
                            (i for i, e in enumerate(self.employees)
                             if e.get("name", "") == name), None)
                        label = (self.punch(prev_idx, kind, 25,
                                            time_text, source=source,
                                            _back=1)
                                 if prev_idx is not None and
                                 self._punch_available(
                                     self.employees[prev_idx], 25, kind)
                                 else None)
                    finally:
                        self.switch(cur_year, cur_month)
                    if label:
                        return label + " ليوم 25 من الشهر الماضي"
            return None
        events = self._punch_events(punches)
        events.append((kind, time_text, _time_min(time_text)
                       + (24 * 60 if kind == "out"
                          and _time_min(time_text) < 6 * 60
                          and events and events[-1][2] >= 12 * 60
                          else 0)))
        # كتابة الحدث الجديد في خانته ثم إعادة التوزيع والحساب
        entries = sum(1 for e in events if e[0] == "in")
        exits = sum(1 for e in events if e[0] == "out")
        slot = ("in%d" % min(entries, 2) if kind == "in"
                else "out%d" % min(exits, 2))
        punches[slot] = time_text
        periods = self.effective_periods(emp, day)
        _slots, late, _complete, _inside, event_periods = \
            self._assign_events(events, periods)
        period = event_periods[-1] if event_periods else 0
        cancelled_absence = ""
        if kind == "in" and len(periods) == 2:
            which = "morning" if period == 0 else "evening"
            if which in shift_absences_of(emp, day):
                # حضر فعلاً في الشفت الذي غُيّب عنه: الحضور يلغي
                # غياب شفته وحده، وغياب الشفت الآخر يبقى كما هو.
                # غياب صباحي لا يمنع دخول العصرية أبداً.
                store = emp.get("shift_absences") or {}
                entry = dict(shift_absences_of(emp, day))
                entry.pop(which, None)
                if entry:
                    store[str(day)] = entry
                else:
                    store.pop(str(day), None)
                if not store:
                    emp.pop("shift_absences", None)
                cancelled_absence = which
        self._recalc_day(idx, day, source=source)
        if kind == "out":
            # الخروج خروج فقط بوقته الفعلي: لا خانة دخول جديدة
            # ولا دخول ثانٍ يُنشأ من عنده في أي مسار خروج
            now_p = emp.get("punches", {}).get(str(day), {})
            ins_after = {k: now_p.get(k) for k in ("in1", "in2")
                         if now_p.get(k)}
            if ins_after != ins_before:
                raise SaveError("الخروج أنشأ دخولاً، رُفض الحفظ")
        # مشرف هذه الخانة وحدها: الخانة النهائية بعد إعادة التوزيع
        final_p = emp.get("punches", {}).get(str(day), {})
        final_slots = [sl for sl in PUNCH_SLOTS
                       if sl.startswith(kind)
                       and final_p.get(sl) == time_text]
        final_slot = slot if slot in final_slots else (
            final_slots[0] if final_slots else slot)
        set_punch_by(emp, day, final_slot, source)
        pop_punch_meta(emp, day, (final_slot,))
        set_punch_by(emp, day, final_slot, source)
        emp.setdefault("marked_by", {})[str(day)] = source
        if kind == "in":
            self._cancel_leave_day(idx, day, source=source)
        self.save()
        label = "دخول" if kind == "in" else "خروج"
        shift_no = (" الشفت الثاني"
                    if len(periods) == 2 and period == 1 else "")
        late_minutes = 0
        if kind == "in":
            start = periods[period][0]
            minutes = _time_min(time_text)
            if minutes > start + 10:
                late_minutes = minutes - start
            if late_minutes:
                label += " متأخر %d دقيقة" % late_minutes
        self.log("%s%s رقم %d — %s — يوم %s (%d/%d) — الساعة %s%s"
                 % (label, shift_no, emp_number(idx),
                    emp.get("name", ""), day, self.month, self.year,
                    arabic_clock(time_text),
                    " — أُلغي غياب الشفت %s لحضوره فعلاً" % (
                        "الصباحي" if cancelled_absence == "morning"
                        else "المسائي") if cancelled_absence else ""),
                 source=source)
        return label + shift_no

    def absence_plan(self, idx, day):
        """خطة الغياب الجماعي لعامل اليوم: ("full"|"two"|"reject",
        سبب الرفض). فترتان فعليتان (شفتان/دوام اليوم شفتان) فيُسأل
        صباحي أم مسائي، وفترة واحدة (شفت واحد/جمعة/ليلي/يدوي)
        فيُغيَّب شفته كاملاً مباشرة."""
        self.apply_shifts()
        emp = self.employees[idx]
        day = int(day)
        status = emp.get("days", {}).get(str(day), "")
        absences = shift_absences_of(emp, day)
        if status == "حاضر":
            return "reject", "حاضر كامل اليوم، فلا غياب له"
        if status in ("سكليف", "إجازة", "إجازة أسبوعية") or \
                leave_of(emp, day):
            return "reject", "محضّر %s اليوم، فلا غياب له" % (
                status or "إجازة")
        if len(absences) == 2:
            return "reject", "غائب الشفتين الصباحي والمسائي من قبل"
        if self.shift_of(idx) is None and \
                not today_exception_of(emp, day) and \
                not self._is_friday(day):
            # بلا شفت لا نعرف أهو واحد أم شفتان، فلا غياب كامل تخميناً
            return "reject", "لم يُضبط شفته، حدد شفته أولاً"
        periods = self.effective_periods(emp, day)
        if len(periods) == 2:
            return "two", ""
        if status:
            return "reject", "محضّر من قبل: %s" % status
        return "full", ""

    def shift_absence_reject(self, idx, day, which):
        """سبب رفض غياب هذا الشفت بعينه، أو "" إن كان متاحاً."""
        emp = self.employees[idx]
        day = int(day)
        absences = shift_absences_of(emp, day)
        label = "الصباحي" if which == "morning" else "المسائي"
        if which in absences:
            return "غائب الشفت %s من قبل، فهذا غياب مكرر" % label
        punches = emp.get("punches", {}).get(str(day), {})
        if which == "morning" and punches.get("in1"):
            return "دخل صباحاً %s، فلا غياب صباحي له" % arabic_clock(
                punches["in1"])
        if which == "evening" and punches.get("in2"):
            return "دخل العصرية %s، فلا غياب مسائي له" % arabic_clock(
                punches["in2"])
        status = emp.get("days", {}).get(str(day), "")
        if status == "حاضر":
            return "حاضر كامل اليوم، فلا غياب له"
        if status in ("سكليف", "إجازة", "إجازة أسبوعية") or \
                leave_of(emp, day):
            return "محضّر %s اليوم، فلا غياب له" % (status or "إجازة")
        if status == "غائب" and not absences:
            return "غائب اليوم كاملاً من قبل، فهذا غياب مكرر"
        return ""

    def mark_shift_absence(self, idx, day, which, source="البوت",
                           time_text=""):
        """تسجيل غياب شفت واحد من الشفتين وحفظه. يرجع نص النتيجة
        أو None عند الرفض (سببه في shift_absence_reject)."""
        if self.shift_absence_reject(idx, day, which):
            return None
        emp = self.employees[idx]
        day = int(day)
        supervisor = source.replace("البوت — ", "").strip()
        store = emp.setdefault("shift_absences", {})
        if not isinstance(store, dict):
            store = emp["shift_absences"] = {}
        entry = dict(shift_absences_of(emp, day))
        entry[which] = {"by": supervisor, "time": time_text or ""}
        store[str(day)] = entry
        punches = emp.get("punches", {}).get(str(day), {})
        if len(entry) == 2:
            status = "غائب"
        elif punches.get("in1") or punches.get("in2"):
            # حضر شفتاً وغاب الآخر: نصف دوام بصدق
            status = "نصف دوام"
        else:
            # غاب شفتاً ولم يدخل بعد: غائب حتى يدخل الشفت الآخر
            status = "غائب"
        emp.setdefault("days", {})[str(day)] = status
        emp.setdefault("marked_by", {})[str(day)] = source
        if time_text and not (punches.get("in1") or punches.get("in2")):
            emp.setdefault("times", {})[str(day)] = time_text
        self.save()
        label = ("غياب الشفت الصباحي" if which == "morning"
                 else "غياب الشفت المسائي")
        self.log("%s رقم %d — %s — يوم %s (%d/%d)%s — حالته الآن %s"
                 % (label, emp_number(idx), emp.get("name", ""), day,
                    self.month, self.year,
                    " — الساعة " + arabic_clock(time_text)
                    if time_text else "", status), source=source)
        return "%s — %s" % (label, status)

    def verify_shift_absence_on_disk(self, idx, day, which, date=None):
        fresh, _fp = self._read_fresh()
        if date is not None:
            year, month = self._period_of_date(date)
        else:
            year, month = self.year, self.month
        period = self._sheet2(fresh).get("periods", {}).get(
            period_key(year, month)) or {}
        emps = period.get("employees") or []
        if not (0 <= idx < len(emps)):
            return False
        return which in shift_absences_of(emps[idx], int(day))


    def absent_options(self, idx, day):
        """خيارا غياب الشفتين مع الوقت: الموجود من دخول/خروج،
        وإلا وقت الشفت نفسه."""
        emp = self.employees[idx]
        day = int(day)
        punches = emp.get("punches", {}).get(str(day), {})
        options = []
        for which, label, slots, span in (
                ("morning", "الصباحي", ("in1", "out1"),
                 "9:00 صباحاً–12:00 ظهراً"),
                ("evening", "المسائي", ("in2", "out2"),
                 "4:00 عصراً–12:00 ليلاً")):
            parts = []
            if punches.get(slots[0]):
                parts.append("دخول " + arabic_clock(punches[slots[0]]))
            if punches.get(slots[1]):
                parts.append("خروج " + arabic_clock(punches[slots[1]]))
            text = "%s: %s" % (label, " — ".join(parts) or span)
            options.append({"which": which, "label": label,
                            "slots": slots, "text": text})
        return options

    def edit_shift_absence(self, idx, day, which, source="البوت",
                           time_text="", date=None):
        """تغييب شفت واحد من التعديل: دخول/خروج ذلك الشفت
        الخاطئ يُزال، وغيابه يُسجل وحده لا اليوم كاملاً،
        والشفت الآخر باقٍ كما هو، مع الوقت في السجل وحفظ
        متحقق بقراءة القرص."""
        day = int(day)
        emp = self.employees[idx]
        option = next(o for o in self.absent_options(idx, day)
                      if o["which"] == which)
        snapshot = copy.deepcopy(emp)
        log_before = copy.deepcopy(self._log_cache)
        log_baseline_before = copy.deepcopy(self._log_baseline)
        try:
            punches = emp.setdefault("punches", {}).setdefault(
                str(day), {})
            for slot in option["slots"]:
                punches.pop(slot, None)
            pop_punch_meta(emp, day, option["slots"])
            store = emp.setdefault("shift_absences", {})
            if not isinstance(store, dict):
                store = emp["shift_absences"] = {}
            entry = dict(shift_absences_of(emp, day))
            entry[which] = {
                "by": source.replace("البوت — ", "").strip(),
                "time": time_text or ""}
            store[str(day)] = entry
            remaining = emp.get("punches", {}).get(str(day), {})
            if len(entry) == 2:
                status = "غائب"
            elif remaining.get("in1") or remaining.get("in2"):
                status = "نصف دوام"
            else:
                status = "غائب"
            emp.setdefault("days", {})[str(day)] = status
            emp.setdefault("marked_by", {})[str(day)] = source
            if not (remaining.get("in1") or remaining.get("in2")):
                emp.setdefault("times", {}).pop(str(day), None)
                if time_text:
                    emp["times"][str(day)] = time_text
            self.save()
            if not self.verify_shift_absence_on_disk(
                    idx, day, which, date=date):
                raise SaveError("قراءة التحقق لا تجد غياب الشفت")
            fresh, _fp = self._read_fresh()
            year, month = (self._period_of_date(date)
                           if date is not None
                           else (self.year, self.month))
            period = self._sheet2(fresh).get("periods", {}).get(
                period_key(year, month)) or {}
            emps = period.get("employees") or []
            disk_p = (emps[idx].get("punches", {}).get(str(day), {})
                      if 0 <= idx < len(emps) else {})
            if any(disk_p.get(slot) for slot in option["slots"]):
                raise SaveError("قراءة التحقق تجد دخول الشفت باقياً")
        except SaveError:
            self.employees[idx] = snapshot
            self._log_cache = log_before
            self._log_baseline = log_baseline_before
            raise
        label = "غياب الشفت " + option["label"]
        text = ("%s رقم %d — %s — يوم %d (%d/%d): %s — حالته "
                "الآن %s" % (label, emp_number(idx),
                             emp.get("name", ""), day, self.month,
                             self.year, option["text"], status))
        self.log(text, source=source)
        return {"ok": True, "text": text, "status": status,
                "label": label}

    def cancel_options(self, idx, day):
        """خيارات إلغاء التحضير بالشفت مع الوقت، الموجود فقط:
        الصباحي (دخول/خروج الشفت الأول)، العصرية (الثاني)،
        والظهر لعامل الفترة الواحدة. كل خيار بنص وقته."""
        emp = self.employees[idx]
        day = int(day)
        punches = emp.get("punches", {}).get(str(day), {})
        periods = self.effective_periods(emp, day)
        def text_of(slots):
            parts = []
            if punches.get(slots[0]):
                parts.append("دخول " + arabic_clock(punches[slots[0]]))
            if punches.get(slots[1]):
                parts.append("خروج " + arabic_clock(punches[slots[1]]))
            return " — ".join(parts)
        options = []
        if len(periods) == 2:
            for which, label, slots in (
                    ("morning", "الصباحي", ("in1", "out1")),
                    ("evening", "العصرية", ("in2", "out2"))):
                if punches.get(slots[0]) or punches.get(slots[1]):
                    options.append({"which": which, "label": label,
                                    "slots": slots,
                                    "text": "%s: %s" % (label,
                                                        text_of(slots))})
        else:
            label = "العصرية" if periods[0][0] >= 16 * 60 else "الظهر"
            slots = ("in1", "out1")
            if punches.get("in1") or punches.get("out1"):
                options.append({"which": "noon", "label": label,
                                "slots": slots,
                                "text": "%s: %s" % (label,
                                                    text_of(slots))})
        return options

    def cancel_attendance_verified(self, idx, day, which,
                                   source="البرنامج", date=None):
        """إلغاء تحضير شفت واحد (صباحي/ظهر/عصرية) أو اليوم
        كاملاً، مع الوقت في السجل، وإعادة حساب النتيجة
        والتأخير من الباقي، ولا تم إلا بعد حفظ متحقق بقراءة
        القرص. يرجع dict ok/text/status أو ok=False/reason."""
        day = int(day)
        emp = self.employees[idx]
        options = self.cancel_options(idx, day)
        if which == "all":
            if not options and not emp.get("days", {}).get(str(day)):
                return {"ok": False,
                        "reason": "لا تحضير مسجل لهذا اليوم أصلاً"}
            label = "اليوم كاملاً"
            detail = "، ".join(o["text"] for o in options) or \
                emp.get("days", {}).get(str(day), "")
            slots = ("in1", "out1", "in2", "out2")
        else:
            option = next((o for o in options
                           if o["which"] == which), None)
            if option is None:
                return {"ok": False,
                        "reason": "لا تحضير مسجل لهذا الشفت"}
            label, detail, slots = (option["label"], option["text"],
                                    option["slots"])
        snapshot = copy.deepcopy(emp)
        log_before = copy.deepcopy(self._log_cache)
        log_baseline_before = copy.deepcopy(self._log_baseline)
        try:
            punches = emp.setdefault("punches", {}).setdefault(
                str(day), {})
            for slot in slots:
                punches.pop(slot, None)
            pop_punch_meta(emp, day, slots)
            if which == "all":
                emp.setdefault("days", {})[str(day)] = ""
                emp.setdefault("times", {}).pop(str(day), None)
                emp.setdefault("marked_by", {}).pop(str(day), None)
                emp["punches"].pop(str(day), None)
                if isinstance(emp.get("shift_absences"), dict):
                    emp["shift_absences"].pop(str(day), None)
                    if not emp["shift_absences"]:
                        emp.pop("shift_absences", None)
            else:
                result = self._recalc_day(
                    idx, day, source=source, clear_if_no_events=True)
                remaining = emp.get("punches", {}).get(str(day), {})
                if not (remaining.get("in1")
                        or remaining.get("in2")):
                    emp.setdefault("times", {}).pop(str(day), None)
                if result["status"]:
                    emp.setdefault("marked_by", {})[str(day)] = source
            self.save()
            # قراءة تحقق: الخانات الملغاة غائبة على القرص فعلاً
            fresh, _fp = self._read_fresh()
            if date is not None:
                year, month = self._period_of_date(date)
            else:
                year, month = self.year, self.month
            period = self._sheet2(fresh).get("periods", {}).get(
                period_key(year, month)) or {}
            emps = period.get("employees") or []
            disk = emps[idx] if 0 <= idx < len(emps) else {}
            disk_p = disk.get("punches", {}).get(str(day), {})
            if any(disk_p.get(slot) for slot in slots):
                raise SaveError("قراءة التحقق تجد الملغي باقياً")
            if which == "all" and disk.get("days", {}).get(
                    str(day)):
                raise SaveError("قراءة التحقق تجد اليوم باقياً")
        except SaveError:
            self.employees[idx] = snapshot
            self._log_cache = log_before
            self._log_baseline = log_baseline_before
            raise
        status = emp.get("days", {}).get(str(day), "")
        text = ("أُلغي تحضير %s رقم %d — %s — يوم %d (%d/%d): %s"
                " — حالته الآن %s"
                % (label, emp_number(idx), emp.get("name", ""), day,
                   self.month, self.year, detail,
                   status or "فارغة"))
        self.log(text, source=source)
        return {"ok": True, "text": text, "status": status,
                "label": label, "detail": detail}

    def set_status(self, emp, day, status, source="البرنامج", number="",
                   time_text=""):
        _old_status = emp.get("days", {}).get(str(day), "")
        _old_punches = dict(emp.get("punches", {}).get(str(day), {}))
        if status in ("حاضر", "نصف دوام", "تأخير"):
            idx = next((i for i, e in enumerate(self.employees)
                        if e is emp), None)
            if idx is not None:
                self._cancel_leave_day(idx, int(day), source=source)
        emp.setdefault("days", {})[str(day)] = status
        # حالة يدوية/كاملة جديدة تلغي غياب الشفت المسجل لذلك اليوم
        # حتى لا يبقى note قديم يناقض الحالة الظاهرة
        if isinstance(emp.get("shift_absences"), dict):
            emp["shift_absences"].pop(str(day), None)
            if not emp["shift_absences"]:
                emp.pop("shift_absences", None)
        if status == "حاضر" and time_text:
            # التحضير اليدوي حاضراً يُحسب تأخيره أيضاً من وقت
            # الرسالة على بداية دوام اليوم الفعلي
            shifts = int(emp.get("shifts", 1) or 1)
            start = self.expected_start(shifts, "in1", int(day), emp=emp)
            start_min = _time_min(start) + 10
            now_min = _time_min(time_text)
            punches = emp.setdefault("punches", {}).setdefault(
                str(day), {})
            if not punches.get("in2"):
                punches["late1"] = now_min > start_min
                punches["late1_min"] = (now_min - (start_min - 10)
                                        if now_min > start_min else 0)
            # التحضير اليدوي حاضراً يُعد دخولاً بوقته، فيقبل الخروج بعده
            if not punches.get("in1") and not punches.get("in2"):
                punches["in1"] = time_text
                set_punch_by(emp, day, "in1", source)
                if _old_status or _old_punches:
                    set_punch_edited(
                        emp, day, "in1",
                        punch_supervisor_name(source) or source,
                        "تعديل يدوي للحالة إلى حاضر كامل", time_text)
            elif _old_status and (_old_status != status or
                                  punch_by_of(emp, day, "in1")
                                  not in ("", source)):
                first_slot = next(
                    (sl for sl in PUNCH_SLOTS if punches.get(sl)), "")
                if first_slot:
                    set_punch_edited(
                        emp, day, first_slot,
                        punch_supervisor_name(source) or source,
                        "تعديل يدوي للحالة إلى حاضر كامل", time_text)
        if status:
            emp.setdefault("marked_by", {})[str(day)] = source
        else:
            emp.setdefault("marked_by", {}).pop(str(day), None)
        times = emp.setdefault("times", {})
        if status and time_text:
            times[str(day)] = time_text
        elif not status:
            times.pop(str(day), None)
            emp.setdefault("punches", {}).pop(str(day), None)
            pop_punch_meta(emp, day)
        self.save()
        self.log("تحضير رقم %s — %s: %s — يوم %s (%d/%d)%s"
                 % (number, emp.get("name", ""), status or "مسح", day,
                    self.month, self.year,
                    " — الساعة " + arabic_clock(time_text)
                    if time_text and status else ""),
                 source=source)



def export_excel(employees, year, month, path, shift_groups=None):
    """حفظ الكشف Excel بشكل الكشف الثاني نفسه: الرقم | الاسم | الأيام."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    days = period_days(year, month)
    end_month = month % 12 + 1
    end_year = year + (1 if month == 12 else 0)
    wb = Workbook()
    ws = wb.active
    ws.title = "كشف حضور"
    ws.sheet_view.rightToLeft = True
    thin = Side(style="thin", color="B0B0B0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    last_col = 4 + len(days)
    ws.merge_cells(start_row=1, start_column=1, end_row=1,
                   end_column=last_col)
    title = ws.cell(row=1, column=1,
                    value="كشف حضور شهر ((%d)) — من 26/%d/%d إلى 25/%d/%d"
                    % (end_month, month, year, end_month, end_year))
    title.font = Font(name="Arial", size=16, bold=True)
    title.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30
    headers = ["الرقم", "الاسم", "مخالفات", "خصم الشهر"] + [str(d) for d in days]
    for col, text in enumerate(headers, start=1):
        cell = ws.cell(row=2, column=col, value=text)
        cell.font = Font(name="Arial", size=12, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="000000")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border
    ws.column_dimensions["A"].width = 10
    ws.column_dimensions["B"].width = 36
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 14
    for col in range(5, last_col + 1):
        ws.column_dimensions[get_column_letter(col)].width = 11
    row = 3
    ordered = []
    if shift_groups:
        for title, group in shift_groups:
            ordered.append(("group", title, len(group)))
            ordered.extend(group)
    else:
        ordered = [i for i, e in enumerate(employees)
                   if e.get("name", "").strip()]
    for idx in ordered:
        if isinstance(idx, tuple):
            ws.merge_cells(start_row=row, start_column=1,
                           end_row=row, end_column=last_col)
            cell = ws.cell(row=row, column=1,
                           value="%s (%d)" % (idx[1], idx[2]))
            cell.font = Font(name="Arial", size=13, bold=True,
                             color="1E3A8A")
            cell.fill = PatternFill("solid", fgColor="DBEAFE")
            cell.alignment = Alignment(horizontal="right",
                                       vertical="center")
            ws.row_dimensions[row].height = 26
            row += 1
            continue
        emp = employees[idx]
        name = emp.get("name", "").strip()
        if not name:
            continue
        band = "DBEAFE" if (idx + 1) % 2 == 0 else "FFFFFF"
        values = [emp_number(idx),
                  ("⚠️ " + name if violation_count(emp) else name),
                  violation_count(emp) or "—",
                  ("%s ريال" % amount_text(deduction_total(emp)))
                  if deduction_total(emp) else "—"] + [
            ((SYMBOL.get(emp.get("days", {}).get(str(d), ""), "")
              + ("\n" + shift_absence_text(emp, d)
                 if shift_absence_text(emp, d) else "")
              + ("\n" + leave_of(emp, d)["type"]
                 if leave_of(emp, d) else ""))
             + ("\n" + " ".join(
                 emp.get("punches", {}).get(str(d), {}).get(k, "")
                 for k in ("in1", "out1", "in2", "out2")
                 if emp.get("punches", {}).get(str(d), {}).get(k))
                if emp.get("punches", {}).get(str(d)) else
                "\n" + emp.get("times", {}).get(str(d), "")
                if emp.get("times", {}).get(str(d), "") else ""))
            for d in days]
        for col, value in enumerate(values, start=1):
            cell = ws.cell(row=row, column=col, value=value)
            cell.font = Font(name="Arial", size=12,
                             bold=(col == 1))
            cell.fill = PatternFill("solid", fgColor=band)
            if col > 4:
                day_x = days[col - 5]
                punches_x = emp.get("punches", {}).get(str(day_x), {})
                sup_x = supervisor_color_of(emp, day_x)
                if punches_x.get("late1") or punches_x.get("late2"):
                    cell.fill = PatternFill("solid", fgColor="FED7AA")
                elif leave_of(emp, day_x):
                    cell.fill = PatternFill(
                        "solid", fgColor=LEAVE_BG.lstrip("#"))
                elif sup_x:
                    cell.fill = PatternFill(
                        "solid", fgColor=sup_x.lstrip("#"))
            cell.alignment = Alignment(
                horizontal="right" if col == 2 else "center",
                vertical="center")
            cell.border = border
        ws.row_dimensions[row].height = 36
        row += 1
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:2"
    rep_ws = wb.create_sheet("تقارير المخالفات")
    rep_ws.sheet_view.rightToLeft = True
    rep_ws.column_dimensions["A"].width = 90
    rep_ws.cell(row=1, column=1,
                value="تقارير المخالفات والإنذارات والخصميات — شهر ((%d))"
                % end_month).font = Font(name="Arial", size=14,
                                         bold=True)
    rrow, rtotal = 2, 0.0
    for idx, emp in enumerate(employees):
        name = emp.get("name", "").strip()
        if not name:
            continue
        for item in violations_of(emp):
            rep_ws.cell(row=rrow, column=1,
                        value=violation_text(emp_number(idx), name,
                                             item))
            rrow += 1
            if item.get("kind") == "deduction":
                rtotal += float(item.get("amount") or 0)
    if rrow == 2:
        rep_ws.cell(row=2, column=1, value="لا مخالفات هذا الشهر")
        rrow = 3
    rep_ws.cell(row=rrow, column=1,
                value="مجموع خصميات الشهر: %s ريال"
                % amount_text(rtotal)).font = Font(
                    name="Arial", size=12, bold=True)
    wb.save(path)
    return path


def find_tesseract():
    found = shutil.which("tesseract")
    if found:
        return found
    for path in (r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                 r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
        if os.path.exists(path):
            return path
    return None


def read_card_number(image_path):
    """يقرأ رقم العامل فقط من صورة الكرت، لا الحروف.

    الشرطة قبل الرقم تُقرأ أحياناً 7 فيصير 1100 مثلاً 71100،
    لذلك تُفحص كل نوافذ الأربعة أرقام داخل أي سلسلة أرقام.
    """
    exe = find_tesseract()
    if not exe:
        raise RuntimeError("برنامج قراءة الصور Tesseract غير موجود "
                           "على الجهاز.")
    for psm in ("11", "4", "6", "3"):
        result = subprocess.run(
            [exe, image_path, "stdout", "--psm", psm, "-c",
             "tessedit_char_whitelist=0123456789"],
            capture_output=True, text=True, timeout=10)
        for run in re.findall(r"\d{4,}", result.stdout or ""):
            for pos in range(len(run) - 3):
                number = int(run[pos:pos + 4])
                if NUMBER_BASE <= number <= NUMBER_BASE + 99:
                    return number
    return None


def read_scan_frame(image_path):
    """يقرأ الرقم المطبوع من إطار كاميرا صفحة الحضور فقط.

    مرساة AZR قبل الرقم أقوى دليل وتكفي وحدها، وإلا تصويت
    قصّات البطاقة؛ التعادل بلا فائز واضح يرجع None فتطلب
    الصفحة تثبيت البطاقة، ولا تخمين أبداً."""
    exe = find_tesseract()
    if not exe:
        raise RuntimeError("برنامج قراءة الصور Tesseract غير موجود "
                           "على الجهاز.")

    def ocr(path):
        try:
            result = subprocess.run(
                [exe, path, "stdout", "--psm", "11"],
                capture_output=True, text=True, timeout=25)
            return result.stdout or ""
        except Exception:
            return ""

    def anchored(text):
        found = set()
        for match in re.finditer(
                r"[Aa][Zz2][RrKk]\s*[-–—]?\s*(\d{4})", text):
            number = int(match.group(1))
            if NUMBER_BASE <= number <= NUMBER_BASE + 99:
                found.add(number)
        return found

    first = ocr(image_path)
    hits = anchored(first)
    if len(hits) == 1:
        return hits.pop()
    extra = []
    try:
        from PIL import Image, ImageOps
        image = Image.open(image_path).convert("L")
        width, height = image.size
        regions = [(0, int(height * 0.45), width, height),
                   (int(width * 0.35), int(height * 0.4), width, height),
                   (0, int(height * 0.65), width, height)]
        for box in regions:
            crop = image.crop(box)
            if crop.width < 1100:
                ratio = min(2.0, 1100 / max(1, crop.width))
                crop = crop.resize((int(crop.width * ratio),
                                    int(crop.height * ratio)))
            crop = ImageOps.autocontrast(crop)
            tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
            crop.save(tmp.name)
            tmp.close()
            extra.append(tmp.name)
    except Exception:
        pass
    texts = [first]
    try:
        for path in extra:
            text = ocr(path)
            texts.append(text)
            hits = anchored(text)
            if len(hits) == 1:
                return hits.pop()
    finally:
        for path in extra:
            try:
                os.remove(path)
            except OSError:
                pass
    votes = {}
    for text in texts:
        seen = set()
        for run in re.findall(r"\d{4,}", text):
            for pos in range(len(run) - 3):
                number = int(run[pos:pos + 4])
                if NUMBER_BASE <= number <= NUMBER_BASE + 99:
                    seen.add(number)
        for number in seen:
            votes[number] = votes.get(number, 0) + 1
    if not votes:
        return None
    ranked = sorted(votes.items(), key=lambda kv: -kv[1])
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return None
    if ranked[0][1] < 2:
        return None
    return ranked[0][0]


def enhanced_card_crops(image_path):
    """قصّ أسفل الكرت حيث الرقم وتكبيره ورفع تباينه قبل القراءة."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return []
    paths = []
    try:
        image = Image.open(image_path).convert("L")
        width, height = image.size
        for top_ratio in (0.55, 0.35):
            crop = image.crop((0, int(height * top_ratio), width, height))
            crop = crop.resize((crop.width * 2, crop.height * 2))
            crop = ImageOps.autocontrast(crop)
            crop = crop.point(lambda p: 255 if p > 160 else 0)
            tmp = tempfile.NamedTemporaryFile(
                suffix=".png", delete=False)
            crop.save(tmp.name)
            tmp.close()
            paths.append(tmp.name)
    except Exception:
        pass
    return paths


def find_soffice():
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    for path in (r"C:\Program Files\LibreOffice\program\soffice.exe",
                 r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"):
        if os.path.exists(path):
            return path
    return None


def export_pdf(employees, year, month, path, shift_groups=None):
    """حفظ الكشف PDF عبر LibreOffice من نفس ملف Excel."""
    soffice = find_soffice()
    if not soffice:
        raise RuntimeError("LibreOffice غير موجود على الجهاز، وهو اللازم "
                           "لإنتاج PDF.")
    with tempfile.TemporaryDirectory() as tmp:
        xlsx = os.path.join(tmp, "kashf2.xlsx")
        export_excel(employees, year, month, xlsx,
                     shift_groups=shift_groups)
        subprocess.run([soffice, "--headless", "--convert-to", "pdf",
                        "--outdir", tmp, xlsx],
                       check=True, timeout=90,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        produced = os.path.join(tmp, "kashf2.pdf")
        if not os.path.exists(produced):
            raise RuntimeError("لم يُنتج ملف PDF.")
        shutil.copy(produced, path)
    return path


# ---------------------------------------------------------------------------
# بوت الإصدار الثاني الخاص (تلقرام) — تحضير الأجانب فقط
# ---------------------------------------------------------------------------
class Bot:
    def __init__(self, data, on_change):
        self.data = data
        self.on_change = on_change
        self.settings = {"token": "", "code": "", "supervisors": [],
                         "names": {}, "offset": 0}
        if os.path.exists(BOT_FILE):
            try:
                with open(BOT_FILE, encoding="utf-8") as f:
                    self.settings.update(json.load(f))
            except Exception:
                pass
        # بأمر المدير 2026-12-31: صلاحية الصفحة لكل المشرفين
        # الحاليين وكل مشرف جديد تلقائياً. السحب اليدوي المقصود
        # يُحفظ في webapp_revoked فلا تعود الصلاحية وحدها.
        if self._ensure_webapp_all_supervisors():
            try:
                self.save_settings()
            except Exception:
                pass
        self.running = False
        self._today_override = None  # للاختبار بمحاكاة وقت وهمي فقط
        self._now_override = None    # للاختبار بمحاكاة وقت وهمي فقط
        self.queue = queue.Queue()
        self.states = {}   # chat_id -> حالة المحادثة
        # إرسال تلقرام في خيط خلفي واحد مرتب: بطء الشبكة أو
        # انقطاعها لا يحبس واجهة Tkinter ولا معالجة رسائل البوت
        self._out_queue = queue.Queue()
        self._out_thread = None
        self._out_lock = threading.Lock()
        self._poll_error_at = 0
        # صور الكرت: 3 قراءات متوازية كحد أقصى، فصورة بطيئة
        # لا تخنق المعالج ولا تحبس رسائل مشرف آخر
        self._photo_sem = threading.BoundedSemaphore(3)
        self._local = threading.local()  # تاريخ الرسالة الجارية
        # منع التكرار جذرياً: نفس update_id لا يُعالج مرتين أبداً،
        # وخيط استطلاع واحد فقط، ونسخة بوت واحدة على الجهاز
        self._start_lock = threading.Lock()
        self._seen_lock = threading.Lock()
        self._seen_updates = set()
        self._seen_order = []
        self._processed_updates = set()
        self._generation = 0
        self._poll_thread = None
        self._instance_lock_fh = None
        self._lock_retry_thread = None
        self.bot_blocked = False
        self._webapp_results = []
        self._webapp_lock = threading.Lock()
        self._webapp_thread = None

    def _now(self):
        return (self._now_override
                or getattr(self._local, "now", None)
                or datetime.datetime.now())

    def _today(self):
        return (self._today_override
                or getattr(self._local, "date", None)
                or self._now().date())

    def ack_offset(self, update_id):
        """offset لا يتقدم إلا بعد معالجة الرسالة فعلاً، فلا تضيع
        رسالة بين الاستطلاع والمعالجة عند إعادة التشغيل."""
        if not update_id:
            return
        if int(update_id) + 1 > int(self.settings.get("offset", 0) or 0):
            self.settings["offset"] = int(update_id) + 1
            try:
                self.save_settings()
            except Exception:
                pass

    def claim_update(self, update_id):
        """True لأول مرة فقط: نفس update_id من أي مصدر (إعادة
        جلب قبل التأكيد، خيط قديم، نسخة ثانية) يُرفض بعدها."""
        if not update_id:
            return True
        uid = int(update_id)
        with self._seen_lock:
            if uid < int(self.settings.get("offset", 0) or 0):
                return False
            if uid in self._seen_updates:
                return False
            self._seen_updates.add(uid)
            self._seen_order.append(uid)
            while len(self._seen_order) > 4000:
                self._seen_updates.discard(self._seen_order.pop(0))
            return True

    def claim_processing(self, update_id):
        """حارس ثانٍ عند المعالجة نفسها: ما عولج لا يُعالج ثانية
        ولو وصل الطابور من طريقين."""
        if not update_id:
            return True
        uid = int(update_id)
        with self._seen_lock:
            if uid in self._processed_updates:
                return False
            self._processed_updates.add(uid)
            if len(self._processed_updates) > 4000:
                self._processed_updates = {
                    x for x in self._processed_updates
                    if x >= uid - 2000}
            return True

    def _acquire_instance_lock(self):
        """قفل ملف حصري: نسخة بوت واحدة تستطلع على هذا الجهاز.
        True إن أخذناه أو كان معنا أصلاً."""
        if self._instance_lock_fh is not None:
            return True
        path = os.path.join(script_dir(), "kashf2_bot.lock")
        try:
            fh = open(path, "a+b")
            fh.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(),
                            fcntl.LOCK_EX | fcntl.LOCK_NB)
        except Exception:
            try:
                fh.close()
            except Exception:
                pass
            return False
        self._instance_lock_fh = fh
        return True

    def _release_instance_lock(self):
        fh, self._instance_lock_fh = self._instance_lock_fh, None
        if fh is None:
            return
        try:
            fh.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        except Exception:
            pass
        try:
            fh.close()
        except Exception:
            pass

    def save_settings(self):
        with _FILE_LOCK:
            _atomic_write_json(BOT_FILE, self.settings)

    def _enqueue_api(self, method, payload, timeout=10, on_done=None):
        """طلب تلقرام صادر في الخلفية بمهلة قصيرة، بالترتيب.
        on_done(result أو None) يُستدعى في خيط الإرسال."""
        with self._out_lock:
            if self._out_thread is None or not self._out_thread.is_alive():
                self._out_thread = threading.Thread(
                    target=self._out_worker, daemon=True)
                self._out_thread.start()
        self._out_queue.put((method, payload, timeout, on_done))

    def _out_worker(self):
        while True:
            method, payload, timeout, on_done = self._out_queue.get()
            try:
                result = self.api(method, payload, timeout=timeout)
            except Exception:
                result = None
            if on_done:
                try:
                    on_done(result)
                except Exception:
                    pass
            self._out_queue.task_done()

    def flush_outgoing(self, timeout=10):
        """انتظار فراغ طابور الإرسال (للاختبار فقط)."""
        done = threading.Event()
        self._enqueue_api("__flush__", {}, timeout=0,
                          on_done=lambda _r: done.set())
        return done.wait(timeout)

    def answer_callback(self, callback_id, alert=""):
        payload = {"callback_query_id": callback_id}
        if alert:
            payload["text"] = alert
            payload["show_alert"] = True
        self._enqueue_api("answerCallbackQuery", payload, timeout=5)

    def api(self, method, payload=None, timeout=30):
        if method == "__flush__":
            return {"ok": True}
        token = self.settings.get("token", "").strip()
        if not token:
            raise RuntimeError("لا يوجد توكن")
        url = "https://api.telegram.org/bot%s/%s" % (token, method)
        body = json.dumps(payload or {}).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def send(self, chat_id, text, buttons=None, silent=False, html=False,
             on_sent=None):
        payload = {"chat_id": chat_id, "text": text, "_on_sent": on_sent}
        if html:
            payload["parse_mode"] = "HTML"
        if silent:
            payload["disable_notification"] = True
        if buttons is None and chat_id in self.states:
            buttons = []
        if buttons is not None:
            # اعتماد 3.18: أُلغيت أزرار المزيد والقائمة الرئيسية
            # وانتهاء وتحديث من كيبورد البوت نهائياً، فلا تظهر في
            # أي رسالة ولو طلبتها خطوة قديمة؛ وإن فرغت اللوحة
            # عادت لوحة صفحة الحضور وحدها.
            buttons = [[b for b in row
                        if b[0] not in ("✔ انتهاء", "انتهاء",
                                        "🏠 القائمة الرئيسية",
                                        "المزيد ⬇", "🔄 تحديث")]
                       for row in buttons]
            buttons = [row for row in buttons if row]
            if not buttons:
                buttons = self.main_buttons(chat_id)
            # أزرار في كيبورد تلقرام نفسه، لا داخل الرسالة
            # زر كيبورد web_app لا يحمل initData أبداً (قاعدة تلقرام)،
            # فزر الصفحة نص عادي يرد البوت عليه بزر inline web_app
            # يحمل initData الموقعة فيتحقق منها الخادم.
            payload["reply_markup"] = {
                "keyboard": [[{"text": label}
                              for label, action in row]
                             for row in buttons],
                "resize_keyboard": True, "is_persistent": True}
        on_sent = payload.pop("_on_sent", None)
        self._enqueue_api(
            "sendMessage", payload, timeout=10,
            on_done=(lambda result: on_sent(
                (result.get("result") or {}).get("message_id")
                if result else None)) if on_sent else None)
        return None  # الإرسال في الخلفية: لا حبس للواجهة أبداً

    def is_manager(self, chat_id):
        manager = self.settings.get("manager_id")
        return bool(manager) and str(chat_id) == str(manager)

    def has_bulk(self, chat_id):
        return (self.is_manager(chat_id)
                or chat_id in self.settings.get("bulk_permission", []))

    def has_names(self, chat_id):
        """صلاحية التحضير بالأسماء: مستقلة، يمنحها المدير وحده."""
        return (self.is_manager(chat_id)
                or chat_id in self.settings.get("names_permission", []))

    def _ensure_webapp_all_supervisors(self):
        """يمنح صلاحية الصفحة لكل مشرف حالي لم يسحبها المدير
        قصداً. يرجع True إن تغيرت الإعدادات وتحتاج حفظاً."""
        granted = self.settings.setdefault("webapp_permission", [])
        revoked = self.settings.setdefault("webapp_revoked", [])
        changed = False
        for chat_id in list(self.settings.get("supervisors", [])):
            if self.is_manager(chat_id) or chat_id in revoked:
                continue
            if chat_id not in granted:
                granted.append(chat_id)
                changed = True
        # تنظيف أي منح قديم لغير مشرف حتى لا يدخل غريب بالرابط
        supervisors = self.settings.get("supervisors", [])
        clean = [c for c in granted if c in supervisors]
        if clean != granted:
            self.settings["webapp_permission"] = clean
            changed = True
        return changed

    def grant_webapp(self, chat_id):
        """منح صريح: يزيل السحب المقصود إن وجد."""
        revoked = self.settings.setdefault("webapp_revoked", [])
        if chat_id in revoked:
            revoked.remove(chat_id)
        granted = self.settings.setdefault("webapp_permission", [])
        if chat_id not in granted and not self.is_manager(chat_id):
            granted.append(chat_id)

    def revoke_webapp(self, chat_id):
        """سحب مقصود من المدير: لا تعود الصلاحية تلقائياً."""
        granted = self.settings.setdefault("webapp_permission", [])
        if chat_id in granted:
            granted.remove(chat_id)
        revoked = self.settings.setdefault("webapp_revoked", [])
        if chat_id not in revoked:
            revoked.append(chat_id)

    def has_webapp(self, chat_id):
        """صلاحية صفحة الحضور: للمدير ولكل مشرف مرتبط تلقائياً،
        إلا من سحبها المدير قصداً. غير المشرف مرفوض دائماً."""
        if self.is_manager(chat_id):
            return True
        return (chat_id in self.settings.get("supervisors", [])
                and chat_id not in self.settings.get(
                    "webapp_revoked", []))

    @staticmethod
    def _inline_keyboard(rows):
        """أزرار inline: webapp:open يفتح صفحة الحضور،
        وwebapp:open:1003 يفتحها على العامل 1003 نفسه (بطاقته)
        بمعامل worker تتعرف عليه الصفحة بعد التحقق."""
        keyboard = []
        for row in rows:
            out = []
            for label, data in row:
                if data == "webapp:open" or str(data).startswith(
                        "webapp:open:"):
                    url = WEBAPP_PAGE_URL
                    number = str(data).rsplit(":", 1)[-1]
                    if number.isdigit():
                        url += "&worker=" + number
                    out.append({"text": label,
                                "web_app": {"url": url}})
                else:
                    out.append({"text": label,
                                "callback_data": data})
            keyboard.append(out)
        return keyboard

    def send_inline(self, chat_id, text, rows, on_sent=None):
        """رسالة بأزرار داخلها، تُرسل في الخلفية؛ on_sent(message_id)
        عند الوصول، فلا تحبس بطء الشبكة الواجهة ولا البوت."""
        payload = {"chat_id": chat_id, "text": text,
                   "reply_markup": {
                       "inline_keyboard": self._inline_keyboard(rows)}}
        self._enqueue_api(
            "sendMessage", payload, timeout=10,
            on_done=lambda result: on_sent(
                (result.get("result") or {}).get("message_id")
                if result else None) if on_sent else None)
        return None

    def edit_inline(self, chat_id, message_id, text, rows,
                    on_done=None):
        if not message_id:
            return False
        payload = {"chat_id": chat_id, "message_id": message_id,
                   "text": text,
                   "reply_markup": {
                       "inline_keyboard": self._inline_keyboard(rows)}}
        self._enqueue_api(
            "editMessageText", payload, timeout=10,
            on_done=(lambda result: on_done(bool(result)))
            if on_done else None)
        return True

    def delete_inline(self, chat_id, message_id, on_fail=None):
        """حذف في الخلفية مرة واحدة؛ فشل الحذف لا يعيد التسجيل،
        وon_fail() عندها لتعديل الرسالة بدل بقائها بأزرارها."""
        if not message_id:
            if on_fail:
                on_fail()
            return False
        self._enqueue_api(
            "deleteMessage",
            {"chat_id": chat_id, "message_id": message_id}, timeout=10,
            on_done=(lambda result: None if result else on_fail())
            if on_fail else None)
        return True

    # ---- إشعار العامل بلا شفت لكل المشرفين ----
    def notify_no_shift(self, idx):
        """إشعار فوري لكل المشرفين المرتبطين بعامل بلا شفت، بأزرار
        داخل الرسالة. مرة واحدة لكل عامل: علامة الإشعار في ملف
        الشفتات المزامن، فلا يتكرر بإعادة تشغيل ولا من جهاز آخر.
        يرجع True إن أُرسل الآن."""
        if not (0 <= idx < len(self.data.employees)):
            return False
        emp = self.data.employees[idx]
        name = emp.get("name", "").strip()
        if not name or self.data.shift_of(idx) is not None:
            return False
        if self.data.no_shift_notified(idx, name):
            return False
        targets = []
        for chat_id in list(self.settings.get("supervisors", [])):
            if str(chat_id) not in [str(t) for t in targets]:
                targets.append(chat_id)
        manager = self.settings.get("manager_id")
        if manager and str(manager) not in [str(t) for t in targets]:
            targets.append(manager)
        if not targets or not self.settings.get("token", "").strip():
            return False  # لا علامة: يُرسل متى ارتبط مشرف وشُغّل البوت
        number = emp_number(idx)
        # العلامة قبل الإرسال حتى لا يكرره جهاز آخر في اللحظة نفسها
        self.data.mark_no_shift_notified(idx, name)
        try:
            self.data.save()
        except Exception:
            pass
        messages = {}
        pending = [len(targets)]

        def _sent(chat_id, message_id):
            if message_id:
                messages[str(chat_id)] = message_id
                store = self.settings.get("no_shift_messages")
                if not isinstance(store, dict):
                    store = {}
                store[str(number)] = {"name": name,
                                      "messages": dict(messages)}
                self.settings["no_shift_messages"] = store
                try:
                    self.save_settings()
                except Exception:
                    pass
            pending[0] -= 1
            if pending[0] <= 0 and not messages:
                self.data.unmark_no_shift_notified(idx)
                try:
                    self.data.save()
                except Exception:
                    pass
        for chat_id in targets:
            self.send_inline(
                chat_id,
                "⚠️ عامل بلا شفت\n%d — %s\nحدد شفته:" % (number, name),
                [[(d["name"], "noshift:%d:%d" % (number, d["id"]))
                  for d in self.data.shift_defs()[i:i + 2]]
                 for i in range(0, len(self.data.shift_defs()), 2)],
                on_sent=lambda mid, c=chat_id: _sent(c, mid))
        return True

    def notify_existing_no_shift(self):
        """الحاليون بلا شفت: إشعار مرة واحدة عند أول تشغيل بعد
        التحديث، والعلامة تمنع التكرار عند كل إعادة تشغيل."""
        count = 0
        for idx in range(len(self.data.employees)):
            try:
                if self.notify_no_shift(idx):
                    count += 1
            except Exception:
                pass
        return count

    def delete_no_shift_alerts(self, idx, value, by, expected_name=None):
        """عند أول تعيين: حذف إشعار بلا شفت من محادثات كل المشرفين
        والمدير، بما فيها رسالة من عيّن نفسه، فلا يبقى زر يُضغط
        بالغلط. وإن تعذّر حذف رسالة عُدّلت إلى نص التعيين بلا أزرار.
        الإشعارات المرسلة قبل حفظ المعرّفات لا تُحذف بهذا الطريق،
        ومن يضغط زرها القديم يرى رسالة التعيين باسم المعيّن."""
        number = emp_number(idx)
        store = self.settings.get("no_shift_messages")
        if not isinstance(store, dict):
            return set()
        entry = store.pop(str(number), None)
        if entry is None:
            return set()
        try:
            self.save_settings()
        except Exception:
            pass
        if not isinstance(entry, dict):
            return set()
        emp = (self.data.employees[idx]
               if 0 <= idx < len(self.data.employees) else None)
        name = emp.get("name", "").strip() if emp else ""
        if entry.get("name") and entry.get("name") != (expected_name or name):
            return set()  # إشعار عامل سابق على الرقم نفسه
        messages = entry.get("messages")
        if not isinstance(messages, dict):
            return set()
        text = ("تم تعيين %s لهذا العامل من قبل المشرف %s"
                % (self.data.shift_name(value), by))
        for chat_id, message_id in messages.items():
            self.delete_inline(
                chat_id, message_id,
                on_fail=lambda c=chat_id, m=message_id:
                self.edit_inline(c, m, text, []))
        return {str(c) for c in messages}

    # ---- إشعار «حُضّر في غير دوامه» (3.19: أفكار 1+2+3+6) ----
    def _off_shift_store(self):
        store = self.settings.get("off_shift_alerts")
        if not isinstance(store, dict):
            store = {}
            self.settings["off_shift_alerts"] = store
        return store

    def _off_shift_key(self, number, day, time_text):
        return "%d-%d-%d:%d:%s" % (self.data.year, self.data.month,
                                    int(day), number, time_text)

    def notify_off_shift(self, idx, day, time_text, supervisor):
        """إشعار فوري لكل المشرفين والمدير بدخول شاذ سُجّل بعد
        تأكيد المشرف، بزر فتح بطاقة العامل وزر إلغاء التحضيرة.
        مرة واحدة لنفس التحضيرة: مفتاحها في الإعدادات يمنع
        التكرار ولو أعيد الإرسال أو شُغّل البرنامج من جديد."""
        info = self.data.off_shift_info(idx, day, time_text)
        if not info:
            return False
        store = self._off_shift_store()
        key = self._off_shift_key(info["number"], day, info["time"])
        if key in store:
            return False
        targets = self._absent_targets()
        if not targets or not self.settings.get("token", "").strip():
            return False
        entry = {"number": info["number"], "name": info["name"],
                 "day": int(day), "time": info["time"],
                 "by": supervisor, "messages": {}}
        store[key] = entry
        try:
            self.save_settings()
        except Exception:
            pass
        text = ("⚠️ تحضير في غير دوامه\n"
                "%d — %s\nدوامه %s، وحُضّر يوم %d الساعة %s\nحضّره: %s\n"
                "إن كان خطأ فألغِه الآن:"
                % (info["number"], info["name"], info["shift_label"],
                   int(day), arabic_clock(info["time"]), supervisor))
        rows = [[("📱 فتح بطاقة العامل",
                  "webapp:open:%d" % info["number"])],
                [("✖ إلغاء التحضيرة", "offshift:cancel:" + key)]]
        for chat_id in targets:
            def _sent(message_id, c=chat_id):
                if message_id:
                    entry["messages"][str(c)] = message_id
                    try:
                        self.save_settings()
                    except Exception:
                        pass
            self.send_inline(chat_id, text, rows, on_sent=_sent)
        return True

    def _close_off_shift_alert(self, key, text):
        """حذف رسائل الإشعار عند الكل أو تعديلها بنص الإغلاق
        بلا أزرار إن تعذّر الحذف، وإزالة مفتاحه من المخزن."""
        store = self._off_shift_store()
        entry = store.pop(key, None)
        try:
            self.save_settings()
        except Exception:
            pass
        if not isinstance(entry, dict):
            return
        for chat_id, message_id in (entry.get("messages")
                                    or {}).items():
            self.delete_inline(
                chat_id, message_id,
                on_fail=lambda c=chat_id, m=message_id:
                self.edit_inline(c, m, text, []))

    def refresh_off_shift_alerts(self):
        """من صُحّح تحضيره الشاذ أو أُلغي من أي طريق يختفي
        إشعاره من عند الكل، فلا يبقى زر على تحضيرة لم تعد موجودة."""
        store = self._off_shift_store()
        for key in list(store):
            entry = store.get(key) or {}
            idx = int(entry.get("number") or 0) - NUMBER_BASE
            day = int(entry.get("day") or 0)
            if not (0 <= idx < len(self.data.employees)) or not day:
                continue
            punches = self.data.employees[idx].get(
                "punches", {}).get(str(day), {})
            still = any(punches.get(slot) == entry.get("time")
                        for slot in ("in1", "in2")) and \
                self.data.off_shift_info(idx, day, entry.get("time"))
            if not still:
                self._close_off_shift_alert(
                    key, "صُحّح تحضير %d — %s أو أُلغي، فانتهى "
                         "إشعار «في غير دوامه» ✓"
                    % (entry.get("number"), entry.get("name", "")))

    def handle_off_shift_callback(self, chat_id, data, callback_id,
                                  message_id):
        """زر «إلغاء التحضيرة» في إشعار في غير دوامه: يلغي شفت
        الدخول الشاذ بمنطق الإلغاء نفسه، ويُسجل باسم من ألغى،
        ويختفي الإشعار من عند الكل. أول إلغاء يعتمد."""
        alert = ""
        if chat_id not in self.settings.get("supervisors", []) \
                and not self.is_manager(chat_id):
            alert = "هذا بوت المشرفين فقط."
        key = str(data).split("offshift:cancel:", 1)[-1]
        entry = self._off_shift_store().get(key)
        if not alert and not isinstance(entry, dict):
            alert = "أُلغيت هذه التحضيرة أو صُحّحت من قبل."
        self.answer_callback(callback_id, alert)
        if alert:
            if isinstance(entry, dict) is False and message_id:
                self.edit_inline(chat_id, message_id, alert, [])
            return
        idx = int(entry["number"]) - NUMBER_BASE
        day = int(entry["day"])
        emp = self.data.employees[idx]
        punches = emp.get("punches", {}).get(str(day), {})
        slot = next((s for s in ("in1", "in2")
                     if punches.get(s) == entry["time"]), None)
        supervisor = self.sup_name(chat_id)
        if slot is None:
            self._close_off_shift_alert(
                key, "صُحّح تحضير %d — %s أو أُلغي، فانتهى "
                     "إشعار «في غير دوامه» ✓"
                % (entry["number"], entry["name"]))
            return
        periods = self.data.effective_periods(emp, day)
        which = ("evening" if slot == "in2" else
                 "morning" if len(periods) == 2 else "noon")
        try:
            result = self.data.cancel_attendance_verified(
                idx, day, which, source="البوت — %s" % supervisor,
                date=self._today())
        except SaveError:
            self.send(chat_id,
                      "⚠️ لم يُحفظ إلغاء تحضيرة %d — %s، أعد "
                      "المحاولة. لم يتغير شيء."
                      % (entry["number"], entry["name"]))
            return
        if not result.get("ok"):
            self.send(chat_id, "⚠️ لم تُلغَ تحضيرة %d — %s: %s"
                      % (entry["number"], entry["name"],
                         result.get("reason", "")))
            return
        self.data.log(
            "أُلغيت تحضيرة في غير دوامه رقم %d — %s — يوم %d "
            "الساعة %s من إشعار المشرفين"
            % (entry["number"], entry["name"], day,
               arabic_clock(entry["time"])),
            source="البوت — %s" % supervisor)
        self._close_off_shift_alert(
            key, "ألغى %s تحضيرة %d — %s في غير دوامه ✓"
            % (supervisor, entry["number"], entry["name"]))
        self.on_change()

    def shift_choice_buttons(self):
        """أزرار كل الشفتات من السجل ديناميكياً، صفان بصف،
        بلا حد لعددها مهما كثرت."""
        defs = self.data.shift_defs()
        return [[(d["name"], "shift%d" % d["id"])
                 for d in defs[i:i + 2]]
                for i in range(0, len(defs), 2)]

    def shift_id_from_text(self, text):
        """اسم شفت مكتوب/مضغوط ← رقمه، قياسياً كان أو مخصصاً."""
        for d in self.data.shift_defs():
            if str(text or "").strip() == d["name"]:
                return d["id"]
        return None

    def assign_shift(self, idx, value, by=None):
        """تعيين شفت، وحذف إشعارات بلا شفت من عند الكل إن كان
        هذا أول تعيين لهذا العامل."""
        was_unset = self.data.shift_of(idx) is None
        self.data.set_shifts(idx, value, by=by)
        if was_unset:
            return self.delete_no_shift_alerts(
                idx, value, by or "مشرف آخر")
        return set()


    # ---- إشعار «لم يحضر» بعد 15 دقيقة من بداية الشفت ----
    ABSENT_SLOTS = {
        "two_am": ("شفتان صباحاً", 9 * 60 + 15, 12 * 60),
        "one": ("شفت واحد", 12 * 60 + 15, 24 * 60),
        "two_pm": ("شفتان عصراً", 16 * 60 + 15, 24 * 60),
        "friday": ("الجمعة", 14 * 60 + 15, 24 * 60),
        # الاستثناء الليلي ودوام اليوم: موعدهما يختلف لكل عامل
        # فيُفحصان لكل عامل على حدة في check_absent_alerts،
        # ولا إشعار قبل بداية الدوام المختار + 15 دقيقة
        "night": ("عمل ليلاً 🌙", 24 * 60, 24 * 60),
        "day1": ("دوام اليوم", 24 * 60, 24 * 60),
        "day2": ("دوام اليوم — الشفت الثاني", 24 * 60, 24 * 60),
    }
    ABSENT_CODES = {"a": "two_am", "o": "one", "p": "two_pm",
                    "f": "friday", "n": "night", "d": "day1",
                    "e": "day2"}

    def _absent_targets(self):
        targets = []
        for chat_id in list(self.settings.get("supervisors", [])):
            if str(chat_id) not in [str(t) for t in targets]:
                targets.append(chat_id)
        manager = self.settings.get("manager_id")
        if manager and str(manager) not in [str(t) for t in targets]:
            targets.append(manager)
        return targets

    @staticmethod
    def _period_of(date):
        if date.day >= 26:
            return date.year, date.month
        if date.month == 1:
            return date.year - 1, 12
        return date.year, date.month - 1

    def _custom_absent_slot(self, slot):
        """«c<رقم الشفت>_<رقم الفترة>» ← (تعريف الشفت, الفترة)."""
        m = re.fullmatch(r"c(\d+)_(\d+)", str(slot or ""))
        if not m:
            return None, None
        d = self.data.shift_def(int(m.group(1)))
        pi = int(m.group(2))
        if not d or pi >= len(d["periods"]):
            return None, None
        return d, pi

    def absent_slot_label(self, slot):
        d, pi = self._custom_absent_slot(slot)
        if d:
            if len(d["periods"]) == 1:
                return d["name"]
            return "%s — %s" % (d["name"],
                                "الفترة الأولى" if pi == 0
                                else "الفترة الثانية")
        return self.ABSENT_SLOTS.get(slot, ("",))[0]

    def absent_candidates(self, slot, date):
        """[(idx, number, name)] من لم يدخلوا لهذا الشفت اليوم.
        لا يشمل من دخل أو غائب أو سكليف أو إجازة أو بلا شفت.
        من اختير له دوام اليوم لا يظهر في إشعار شفته الأصلي،
        بل في إشعار دوام اليوم عند بداية دوامه المختار + 15."""
        day = str(date.day)
        out = []
        for idx, emp in enumerate(self.data.employees_for_date(date)):
            name = emp.get("name", "").strip()
            if not name:
                continue
            exc = night_exception_of(emp, day)
            sched = day_schedule_of(emp, day)
            if slot == "night":
                if not exc:
                    continue
            elif slot in ("day1", "day2"):
                if not sched:
                    continue
                if slot == "day2" and sched["type"] != "two":
                    continue
            elif exc or sched:
                continue  # لا إشعار شفت أصلي لمن له دوام اليوم
            shifts = self.data.shift_of(idx)
            if shifts is None and not exc and not sched:
                continue
            custom_def, custom_pi = self._custom_absent_slot(slot)
            if slot == "two_am" and shifts != 2:
                continue
            if slot == "one" and shifts != 1:
                continue
            if slot == "two_pm" and shifts != 2:
                continue
            if custom_def and shifts != custom_def["id"]:
                continue
            status = emp.get("days", {}).get(day, "")
            if status == "إجازة" or leave_of(emp, day):
                continue  # في إجازة: لا إشعار لم يحضر
            punches = emp.get("punches", {}).get(day, {})
            if slot in ("two_pm", "day2") or custom_pi == 1:
                if punches.get("in2"):
                    continue
                absences = shift_absences_of(emp, day)
                if "evening" in absences:
                    continue  # غائب مسائياً: لا إشعار عصرية
                # غائب صباحياً فقط ما زال معنياً بالعصرية فيُشعر عنها،
                # ودخل الشفت الثاني وحده أو أكمل اليوم: لا إشعار
                if status not in ("", "نصف دوام") and \
                        "morning" not in absences:
                    continue
                if slot == "day2" and status == "نصف دوام" \
                        and not punches.get("in1"):
                    continue
            else:
                if punches.get("in1") or punches.get("in2"):
                    continue
                if status:
                    continue
            out.append((idx, emp_number(idx), name))
        return out

    def _absent_key(self, slot, date):
        return "%s|%s" % (date.isoformat(), slot)

    def _absent_local(self):
        store = self.settings.get("absent_alert_messages")
        if not isinstance(store, dict):
            store = {}
            self.settings["absent_alert_messages"] = store
        return store

    def _absent_remaining(self, key, date):
        """عمال الإشعار الباقون بلا معالجة وما زالوا لم يدخلوا."""
        alerts = self.data.absent_alerts()
        entry = alerts.get(key) or {}
        slot = entry.get("slot", "")
        workers = entry.get("workers") or {}
        current = {number: (idx, name) for idx, number, name
                   in self.absent_candidates(slot, date)}
        remaining = []
        for num_text, info in workers.items():
            if not isinstance(info, dict) or info.get("handled_by"):
                continue
            number = int(num_text)
            if number in current and current[number][1] == info.get("name"):
                remaining.append((current[number][0], number,
                                  info.get("name", "")))
        remaining.sort(key=lambda c: c[1])
        return remaining

    def _absent_list_view(self, key, date, page):
        entry = self.data.absent_alerts().get(key) or {}
        label = self.absent_slot_label(entry.get("slot", ""))
        remaining = self._absent_remaining(key, date)
        pages = max(1, (len(remaining) + 7) // 8)
        page = max(0, min(page, pages - 1))
        code = next((c for c, s in self.ABSENT_CODES.items()
                     if s == entry.get("slot")), entry.get("slot", ""))
        stamp = date.strftime("%Y%m%d")
        lines = ["⚠️ لم يحضروا بعد — %s (%d)" % (label, len(remaining))]
        lines += ["%d — %s" % (number, name)
                  for _idx, number, name in remaining]
        lines.append("اضغط عاملاً لفتح صفحة الحضور على بطاقته:")
        if pages > 1:
            lines.append("الدفعة %d من %d" % (page + 1, pages))
        # اعتماد 3.18: زر العامل يفتح صفحة الحضور على بطاقته
        # نفسه بدل قائمة إجراءات داخل الرسالة؛ الغياب وتغيير
        # الشفت ودوام اليوم كلها في الصفحة.
        rows = [[("📱 %d — %s" % (number, name[:34]),
                  "webapp:open:%d" % number)]
                for _idx, number, name
                in remaining[page * 8:(page + 1) * 8]]
        nav = []
        if page > 0:
            nav.append(("السابق",
                        "absent:%s:%s:page:%d" % (code, stamp, page - 1)))
        if page < pages - 1:
            nav.append(("التالي",
                        "absent:%s:%s:page:%d" % (code, stamp, page + 1)))
        if nav:
            rows.append(nav)
        return "\n".join(lines), rows, page

    def refresh_absent_alert(self, key, date=None):
        """تحديث رسائل الإشعار عند الكل: من عولج أو دخل يختفي،
        وإن لم يبقَ أحد تُحذف الرسالة."""
        date = date or self._today()
        store = self._absent_local()
        local = store.get(key)
        if not isinstance(local, dict):
            return
        messages = local.get("messages") or {}
        views = local.setdefault("views", {})
        remaining = self._absent_remaining(key, date)
        changed = False
        for chat_text in list(messages):
            message_id = messages[chat_text]
            view = views.get(chat_text) or {}
            if not remaining:
                self.delete_inline(
                    chat_text, message_id,
                    on_fail=lambda c=chat_text, m=message_id:
                    self.edit_inline(
                        c, m,
                        "انتهى إشعار لم يحضروا: عولج الجميع أو دخلوا ✓",
                        []))
                messages.pop(chat_text, None)
                views.pop(chat_text, None)
                changed = True
                continue
            if view.get("mode") in ("action", "shift", "confirm",
                                    "night", "today"):
                number = view.get("number")
                if number in [n for _i, n, _nm in remaining]:
                    continue  # ما زال يعالجه: لا نسحب الرسالة منه
                # عولج أو دخل وهو ينظر: أعد رسالته لقائمة الباقين
                view = {"mode": "list", "page": view.get("page", 0)}
                views[chat_text] = view
            text, rows, page = self._absent_list_view(
                key, date, view.get("page", 0))
            view["page"] = page
            signature = text + "|" + str(rows)
            if view.get("signature") == signature:
                continue
            views[chat_text] = view

            def _edited(ok, v=view, sig=signature):
                if ok:
                    v["signature"] = sig
                else:
                    v.pop("signature", None)
            self.edit_inline(chat_text, message_id, text, rows,
                             on_done=_edited)
            changed = True
        if not messages:
            store.pop(key, None)
            changed = True
        if changed:
            try:
                self.save_settings()
            except Exception:
                pass

    def send_absent_alert(self, slot, date, candidates):
        """إرسال إشعار شفت لكل المشرفين والمدير مرة واحدة لكل عامل."""
        key = self._absent_key(slot, date)
        targets = self._absent_targets()
        if not candidates or not targets or not self.settings.get(
                "token", "").strip():
            return 0
        alerts = self.data.absent_alerts()
        entry = alerts.get(key)
        if not isinstance(entry, dict):
            entry = {"date": date.isoformat(), "slot": slot, "workers": {}}
            alerts[key] = entry
        workers = entry.setdefault("workers", {})
        fresh = []
        for idx, number, name in candidates:
            info = workers.get(str(number))
            if isinstance(info, dict) and info.get("name") == name:
                continue  # أُرسل له من قبل: لا تكرار لنفس العامل
            workers[str(number)] = {"name": name}
            fresh.append((idx, number, name))
        if not fresh:
            return 0
        # العلامة قبل الإرسال حتى لا يكرره جهاز آخر في اللحظة نفسها
        self.data.save_absent_alerts(alerts)
        try:
            self.data.save()
        except Exception:
            pass
        store = self._absent_local()
        local = store.get(key)
        if not isinstance(local, dict):
            local = {"messages": {}, "views": {}}
            store[key] = local
        sent = 0
        for chat_id in targets:
            if str(chat_id) in local["messages"]:
                # رسالته موجودة: حدّثها بالجدد بدل رسالة ثانية
                view = local["views"].get(str(chat_id)) or {}
                if view.get("mode", "list") == "list":
                    view.pop("signature", None)
                    local["views"][str(chat_id)] = view
                sent += 1
                continue
            text, rows, page = self._absent_list_view(key, date, 0)
            sent += 1

            def _sent(message_id, c=chat_id, t=text, r=rows, pg=page):
                if message_id:
                    local["messages"][str(c)] = message_id
                    local["views"][str(c)] = {
                        "mode": "list", "page": pg,
                        "signature": t + "|" + str(r)}
                    try:
                        self.save_settings()
                    except Exception:
                        pass
            self.send_inline(chat_id, text, rows, on_sent=_sent)
        try:
            self.save_settings()
        except Exception:
            pass
        if not sent:
            # لم يصل أحد: امسح علامة الجدد ليُعاد الإرسال لاحقاً
            alerts = self.data.absent_alerts()
            entry = alerts.get(key) or {}
            for _idx, number, _name in fresh:
                (entry.get("workers") or {}).pop(str(number), None)
            self.data.save_absent_alerts(alerts)
            return 0
        self.refresh_absent_alert(key, date)
        return len(fresh)

    # ---- إشعار «لم يخرج» بعد وقت الخروج بـ10 دقائق ----
    def noexit_candidates(self, work_date, now):
        """[(slot, idx, number, name, entry, due_end)] من دخل
        ولم يخرج بعد نهاية فترته بـ10 دقائق."""
        out = []
        day = work_date.day
        for idx, emp in enumerate(
                self.data.employees_for_date(work_date)):
            name = emp.get("name", "").strip()
            if not name:
                continue
            punches = emp.get("punches", {}).get(str(day), {})
            periods = self.data.effective_periods(emp, day)
            for pi, (start, end) in enumerate(periods):
                in_slot = "in1" if pi == 0 else "in2"
                out_slot = "out1" if pi == 0 else "out2"
                if not punches.get(in_slot) or punches.get(out_slot):
                    continue
                if pi == 0 and punches.get("in2"):
                    continue  # عاد للعصرية: لم يعد داخلاً صباحاً
                due = (datetime.datetime.combine(work_date,
                       datetime.time()) +
                       datetime.timedelta(minutes=end + 10))
                if now < due:
                    continue
                if end == 720 and len(periods) == 2:
                    slot, cap = "noon", due.replace(
                        hour=23, minute=59)
                elif end == 1440:
                    slot = "night"
                    cap = due + datetime.timedelta(hours=6)
                else:
                    slot = "exc%d" % end
                    cap = due + datetime.timedelta(hours=6)
                if now > cap:
                    continue
                out.append((slot, idx, emp_number(idx), name,
                            punches[in_slot], end))
        return out

    def _noexit_local(self):
        store = self.settings.get("noexit_alert_messages")
        if not isinstance(store, dict):
            store = {}
            self.settings["noexit_alert_messages"] = store
        return store

    def _noexit_remaining(self, key, work_date, now):
        alerts = self.data.noexit_alerts()
        entry = alerts.get(key) or {}
        slot = entry.get("slot", "")
        workers = entry.get("workers") or {}
        current = {number: (idx, name, entry_t, end)
                   for s_, idx, number, name, entry_t, end
                   in self.noexit_candidates(work_date, now)
                   if s_ == slot}
        remaining = []
        for num_text, info in workers.items():
            if not isinstance(info, dict) or info.get("handled_by"):
                continue
            number = int(num_text)
            if number in current and \
                    current[number][1] == info.get("name"):
                remaining.append((current[number][0], number,
                                  info.get("name", ""),
                                  current[number][2],
                                  current[number][3]))
        remaining.sort(key=lambda c: c[1])
        return remaining

    def _noexit_view(self, key, work_date, now, page):
        entry = self.data.noexit_alerts().get(key) or {}
        slot = entry.get("slot", "")
        label = ("خروج الظهر" if slot == "noon" else
                 "خروج الليل" if slot == "night" else "خروج دوامه")
        remaining = self._noexit_remaining(key, work_date, now)
        pages = max(1, (len(remaining) + 7) // 8)
        page = max(0, min(page, pages - 1))
        stamp = work_date.strftime("%Y%m%d")
        lines = ["⚠️ لم يخرجوا بعد — %s — يوم %d (%d)"
                 % (label, work_date.day, len(remaining))]
        for _i, number, name, entry_t, end in remaining:
            due_text = ("12:00 ليلاً" if end == 1440 else
                        arabic_clock("%02d:%02d" % (end // 60,
                                                    end % 60)))
            lines.append("%d — %s: دخل %s، وخروجه المستحق %s"
                         % (number, name, arabic_clock(entry_t),
                            due_text))
        rows = [[("🔴 تسجيل خروج %d — %s" % (number, name[:28]),
                  "noexit:%s:%s:exit:%d" % (slot, stamp, number))]
                for _i, number, name, _e, _end
                in remaining[page * 8:(page + 1) * 8]]
        nav = []
        if page > 0:
            nav.append(("السابق", "noexit:%s:%s:page:%d"
                        % (slot, stamp, page - 1)))
        if page < pages - 1:
            nav.append(("التالي", "noexit:%s:%s:page:%d"
                        % (slot, stamp, page + 1)))
        if nav:
            rows.append(nav)
        rows.append([("تركها", "noexit:%s:%s:leave" % (slot, stamp))])
        return "\n".join(lines), rows, page

    def refresh_noexit_alert(self, key, work_date, now=None):
        now = now or self._now()
        store = self._noexit_local()
        local = store.get(key)
        if not isinstance(local, dict):
            return
        messages = local.get("messages") or {}
        views = local.setdefault("views", {})
        remaining = self._noexit_remaining(key, work_date, now)
        changed = False
        for chat_text in list(messages):
            message_id = messages[chat_text]
            if not remaining:
                self.delete_inline(
                    chat_text, message_id,
                    on_fail=lambda c=chat_text, m=message_id:
                    self.edit_inline(
                        c, m, "انتهى إشعار لم يخرجوا: خرج الجميع ✓",
                        []))
                messages.pop(chat_text, None)
                views.pop(chat_text, None)
                changed = True
                continue
            view = views.get(chat_text) or {"page": 0}
            text, rows, page = self._noexit_view(
                key, work_date, now, view.get("page", 0))
            signature = text + "|" + str(rows)
            if view.get("signature") == signature:
                continue
            views[chat_text] = {"page": page,
                                "signature": signature}
            self.edit_inline(chat_text, message_id, text, rows)
            changed = True
        if not messages:
            store.pop(key, None)
            changed = True
        if changed:
            try:
                self.save_settings()
            except Exception:
                pass

    def check_noexit_alerts(self, now=None):
        now = now or self._now()
        sent = 0
        # يوم الدوام اليوم وأمس (خروج الليل 12:10 بعد منتصف
        # الليل على يوم الدوام نفسه، وحد الشهر كذلك)
        for work_date in (now.date(),
                          now.date() - datetime.timedelta(days=1)):
            with self.data.period_context(work_date):
                groups = {}
                for cand in self.noexit_candidates(work_date, now):
                    groups.setdefault(cand[0], []).append(cand)
                for slot, candidates in groups.items():
                    key = "%s|%s" % (work_date.isoformat(), slot)
                    alerts = self.data.noexit_alerts()
                    entry = alerts.get(key)
                    if not isinstance(entry, dict):
                        entry = {"date": work_date.isoformat(),
                                 "slot": slot, "workers": {}}
                        alerts[key] = entry
                    workers = entry.setdefault("workers", {})
                    fresh = []
                    for _s, idx, number, name, _e, _end in candidates:
                        info = workers.get(str(number))
                        if isinstance(info, dict) and \
                                info.get("name") == name:
                            continue
                        workers[str(number)] = {"name": name}
                        fresh.append(number)
                    targets = self._absent_targets()
                    if fresh and targets and self.settings.get(
                            "token", "").strip():
                        self.data.save_noexit_alerts(alerts)
                        store = self._noexit_local()
                        local = store.get(key)
                        if not isinstance(local, dict):
                            local = {"messages": {}, "views": {}}
                            store[key] = local
                        text, rows, page = self._noexit_view(
                            key, work_date, now, 0)
                        for chat_id in targets:
                            if str(chat_id) in local["messages"]:
                                continue
                            def _sent(message_id, c=chat_id,
                                      t=text, r=rows, pg=page,
                                      loc=local):
                                if message_id:
                                    loc["messages"][str(c)] = \
                                        message_id
                                    loc["views"][str(c)] = {
                                        "page": pg,
                                        "signature": t + "|" + str(r)}
                                    try:
                                        self.save_settings()
                                    except Exception:
                                        pass
                            self.send_inline(chat_id, text, rows,
                                             on_sent=_sent)
                            sent += 1
                        try:
                            self.save_settings()
                        except Exception:
                            pass
                    self.refresh_noexit_alert(key, work_date, now)
        return sent

    def handle_noexit_callback(self, chat_id, data, callback_id,
                               message_id, time_text):
        parts = str(data).split(":")
        supervisor_ok = (chat_id in self.settings.get(
            "supervisors", []) or self.is_manager(chat_id))
        alert = "" if supervisor_ok else "هذا بوت المشرفين فقط."
        try:
            _tag, slot, stamp, action = parts[:4]
            work_date = datetime.datetime.strptime(
                stamp, "%Y%m%d").date()
            number = int(parts[4]) if len(parts) > 4 else 0
        except Exception:
            slot, work_date, action, number = "", None, "", 0
            alert = alert or "انتهت هذه الرسالة."
        key = ("%s|%s" % (work_date.isoformat(), slot)
               if work_date else "")
        info = {}
        if work_date and number:
            entry = self.data.noexit_alerts().get(key) or {}
            info = (entry.get("workers") or {}).get(
                str(number)) or {}
            if not alert and info.get("handled_by"):
                alert = ("عالج المشرف %s العامل %d — %s قبلك: %s، "
                         "ولم يتغير شيء."
                         % (info["handled_by"], number,
                            info.get("name", ""),
                            info.get("action", "معالجة")))
        self.answer_callback(callback_id, alert)
        if not supervisor_ok or not work_date or not slot:
            return True
        store = self._noexit_local()
        local = store.get(key)
        if not isinstance(local, dict):
            local = {"messages": {}, "views": {}}
            store[key] = local
        if message_id:
            local["messages"][str(chat_id)] = message_id
        now = self._now()
        if action == "leave":
            self.delete_inline(
                chat_id, message_id,
                on_fail=lambda: self.edit_inline(
                    chat_id, message_id,
                    "أُغلق إشعار لم يخرجوا عندك.", []))
            local["messages"].pop(str(chat_id), None)
            local.get("views", {}).pop(str(chat_id), None)
            if not local["messages"]:
                store.pop(key, None)
            self.save_settings()
            return True
        if action == "page":
            text, rows, page = self._noexit_view(
                key, work_date, now, number)
            local.setdefault("views", {})[str(chat_id)] = {
                "page": page, "signature": text + "|" + str(rows)}
            self.save_settings()
            self.edit_inline(chat_id, message_id, text, rows)
            return True
        if action != "exit" or info.get("handled_by"):
            with self.data.period_context(work_date):
                self.refresh_noexit_alert(key, work_date, now)
            return True
        idx = number - NUMBER_BASE
        supervisor = self.sup_name(chat_id)
        with self.data.period_context(work_date):
            remaining = {n for _i, n, _nm, _e, _end in
                         self._noexit_remaining(key, work_date, now)}
            if number not in remaining:
                self.refresh_noexit_alert(key, work_date, now)
                return True
            try:
                result = self.data.punch_verified(
                    idx, "out", work_date.day,
                    now.strftime("%H:%M"),
                    source="البوت — %s" % supervisor,
                    date=work_date)
            except SaveError:
                self.edit_inline(
                    chat_id, message_id,
                    "⚠️ لم يُحفظ خروج %d، أعد المحاولة." % number,
                    [])
                return True
            if not result.get("ok"):
                self.edit_inline(
                    chat_id, message_id,
                    "لم يُسجل خروج %d: %s"
                    % (number, result.get("reason", "")), [])
                return True
            alerts = self.data.noexit_alerts()
            entry = alerts.get(key) or {}
            workers = entry.setdefault("workers", {})
            workers[str(number)] = {
                "name": info.get("name", ""),
                "handled_by": supervisor,
                "action": "سجل خروجه %s" % arabic_clock(
                    now.strftime("%H:%M"))}
            alerts[key] = entry
            self.data.save_noexit_alerts(alerts)
            self.on_change()
            self.refresh_noexit_alert(key, work_date, now)
        return True

    def check_absent_alerts(self, now=None):
        now = now or self._now()
        self.data.apply_pending_shifts(now=now)
        with self.data.period_context(now.date()):
            return self._check_absent_alerts_inner(now)

    def _check_absent_alerts_inner(self, now=None):
        """فحص دوري: إرسال ما حان وقته (ولو فات والشفت لم ينتهِ
        فيُرسل فوراً عند التشغيل)، وتحديث المفتوح بمن دخل."""
        now = now or self._now()
        date = now.date()
        minutes = now.hour * 60 + now.minute
        if date.weekday() == 4:  # الجمعة للكل 2:15
            slots = ["friday"]
        else:
            slots = ["two_am", "one", "two_pm"]
        sent = 0
        for slot in slots:
            _label, start, end = self.ABSENT_SLOTS[slot]
            if start <= minutes < end:
                sent += self.send_absent_alert(
                    slot, date, self.absent_candidates(slot, date))
        # الشفتات المخصصة بلا حد لعددها: إشعار لكل فترة بعد
        # بدايتها بـ15 دقيقة، والجمعة للكل كما هي فلا إشعار مخصص
        if date.weekday() != 4:
            for d in self.data.shift_defs():
                if d["builtin"]:
                    continue
                for pi, (start, end) in enumerate(d["periods"]):
                    at = minutes + 1440 if end > 1440 and \
                        minutes + 1440 < end else minutes
                    if start + 15 <= at < end:
                        slot = "c%d_%d" % (d["id"], pi)
                        sent += self.send_absent_alert(
                            slot, date,
                            self.absent_candidates(slot, date))
        # عامل الاستثناء الليلي ودوام اليوم: لا إشعار قبل بداية
        # دوامه المختار + 15 دقيقة (شفت واحد اليوم 12:15 ظهراً)،
        # وإن لم يدخل بعدها وصل إشعار لكل المشرفين كالمعتاد،
        # ولشفتي اليوم إشعار لكل فترة على حدة
        for slot in ("night", "day1", "day2"):
            due = []
            for idx, number, name in self.absent_candidates(
                    slot, date):
                emp = self.data.employees[idx]
                periods = self.data.effective_periods(emp, date.day)
                period = periods[1] if slot == "day2" \
                    and len(periods) == 2 else periods[0]
                if period[0] + 15 <= minutes < period[1]:
                    due.append((idx, number, name))
            if due:
                sent += self.send_absent_alert(slot, date, due)
        # تحديث إشعارات اليوم المفتوحة: من دخل يختفي من عند الكل
        for key in list(self._absent_local()):
            if key.startswith(date.isoformat() + "|"):
                self.refresh_absent_alert(key, date)
        # إشعار لم يخرج بعد وقت الخروج بـ10 دقائق
        try:
            sent += self.check_noexit_alerts(now)
        except Exception:
            pass
        return sent

    def _absent_alert_loop(self, generation=None):
        while self.running and (generation is None
                                or generation == self._generation):
            try:
                self.check_absent_alerts()
            except Exception:
                pass
            threading.Event().wait(30)

    def _absent_handled_text(self, info, number, name):
        return ("عالج المشرف %s العامل %d — %s قبلك: %s، "
                "ولم يتغير شيء."
                % (info.get("handled_by", "مشرف آخر"), number, name,
                   info.get("action", "معالجة")))

    def handle_absent_callback(self, chat_id, data, callback_id,
                               message_id, time_text):
        """أزرار إشعار لم يحضر داخل الرسالة. يرجع True إن عولج."""
        parts = str(data).split(":")
        alert = ""
        supervisor_ok = (chat_id in self.settings.get("supervisors", [])
                         or self.is_manager(chat_id))
        if not supervisor_ok:
            alert = "هذا بوت المشرفين فقط."
        try:
            _tag, code, stamp, action = parts[:4]
            slot = self.ABSENT_CODES.get(code, code)
            if slot not in self.ABSENT_SLOTS and \
                    not self._custom_absent_slot(slot)[0]:
                raise ValueError("خانة إشعار غير معروفة")
            date = datetime.datetime.strptime(stamp, "%Y%m%d").date()
            number = int(parts[4]) if len(parts) > 4 else 0
            extra = parts[5] if len(parts) > 5 else ""
        except Exception:
            slot, date, action, number, extra = "", None, "", 0, ""
            alert = alert or "انتهت هذه الرسالة."
        today = self._today()
        key = self._absent_key(slot, date) if date else ""
        info = {}
        name = ""
        if date and date != today:
            alert = alert or "انتهت هذه الرسالة، لم يُسجل شيء."
        if date == today and number:
            entry = self.data.absent_alerts().get(key) or {}
            info = (entry.get("workers") or {}).get(str(number)) or {}
            name = info.get("name", "")
            if not alert and info.get("handled_by"):
                alert = self._absent_handled_text(info, number, name)
        self.answer_callback(callback_id, alert)
        if not supervisor_ok or date != today or not slot:
            if date != today or not slot:
                self.edit_inline(chat_id, message_id,
                                 "انتهت هذه الرسالة، لم يُسجل شيء.", [])
            return True
        store = self._absent_local()
        local = store.get(key)
        if not isinstance(local, dict):
            local = {"messages": {}, "views": {}}
            store[key] = local
        if message_id:
            local["messages"][str(chat_id)] = message_id
        views = local.setdefault("views", {})
        view = views.get(str(chat_id)) or {"mode": "list", "page": 0}

        def show_list(page=None):
            text, rows, page = self._absent_list_view(
                key, today, view.get("page", 0) if page is None else page)
            views[str(chat_id)] = {
                "mode": "list", "page": page,
                "signature": text + "|" + str(rows)}
            self.save_settings()
            self.edit_inline(chat_id, message_id, text, rows)

        if action == "page":
            show_list(number)  # number هنا رقم الدفعة
            return True
        if action == "back":
            show_list()
            return True
        if action == "leave":
            # تركها الآن: يغلق عند هذا المشرف فقط ويبقى عند الباقين
            self.delete_inline(
                chat_id, message_id,
                on_fail=lambda: self.edit_inline(
                    chat_id, message_id,
                    "أُغلق إشعار لم يحضروا عندك.", []))
            local["messages"].pop(str(chat_id), None)
            views.pop(str(chat_id), None)
            if not local["messages"]:
                store.pop(key, None)
            self.save_settings()
            return True
        # بقية الإجراءات على عامل بعينه
        remaining = {n: (i, nm) for i, n, nm
                     in self._absent_remaining(key, today)}
        if info.get("handled_by"):
            self.refresh_absent_alert(key, today)
            if self._absent_remaining(key, today):
                show_list()
            return True
        if number not in remaining:
            # دخل بعد الإشعار أو لم يعد معنياً: يختفي من عند الكل
            self.refresh_absent_alert(key, today)
            if self._absent_remaining(key, today):
                show_list()
            return True
        idx, name = remaining[number]
        supervisor = self.sup_name(chat_id)
        source = "البوت — %s" % supervisor
        base = "absent:%s:%s" % (code, stamp)
        if action == "pick":
            views[str(chat_id)] = {"mode": "action", "number": number,
                                   "page": view.get("page", 0)}
            self.save_settings()
            self.edit_inline(
                chat_id, message_id,
                "%d — %s لم يحضر، ما الإجراء؟" % (number, name),
                [[("❌ غياب", "%s:absent:%d" % (base, number)),
                  ("🔁 تغيير شفته", "%s:shift:%d" % (base, number))],
                 [("دوام اليوم", "%s:today:%d" % (base, number)),
                  ("إزالة العامل", "%s:remove:%d" % (base, number))],
                 [("تركها الآن", "%s:leave" % base),
                  ("رجوع", "%s:back" % base)]])
            return True
        if action == "shift":
            views[str(chat_id)] = {"mode": "shift", "number": number,
                                   "page": view.get("page", 0)}
            self.save_settings()
            self.edit_inline(
                chat_id, message_id,
                "%d — %s: اختر شفته الجديد:" % (number, name),
                [[(d["name"], "%s:setshift%d:%d"
                   % (base, d["id"], number))
                  for d in self.data.shift_defs()[i:i + 2]]
                 for i in range(0, len(self.data.shift_defs()), 2)] +
                [[("رجوع", "%s:back" % base)]])
            return True
        if action == "today":
            views[str(chat_id)] = {"mode": "today", "number": number,
                                   "page": view.get("page", 0)}
            self.save_settings()
            emp = self.data.employees[idx]
            current = today_exception_text(emp, today.day)
            rows = [[("شفت واحد اليوم",
                      "%s:todayone:%d" % (base, number)),
                     ("شفتان اليوم",
                      "%s:todaytwo:%d" % (base, number))]] + \
                [[(d["name"] + " اليوم",
                   "%s:todayshift%d:%d" % (base, d["id"], number))
                  for d in self.data.shift_defs()
                  if not d["builtin"]][i:i + 2]
                 for i in range(0, len([d for d in
                                        self.data.shift_defs()
                                        if not d["builtin"]]), 2)] + \
                [[("🌙 عمل ليلاً", "%s:night:%d" % (base, number)),
                  ("وقت يدوي", "%s:todaymanual:%d" % (base, number))]]
            if current:
                rows.append([("إلغاء دوام اليوم",
                              "%s:todaycancel:%d" % (base, number))])
            rows.append([("رجوع", "%s:back" % base)])
            self.edit_inline(
                chat_id, message_id,
                "دوام اليوم %d — %s\nشفته الأصلي: %s%s\n"
                "اختر دوامه لليوم فقط، وشفته الأصلي لا يتغير "
                "لباقي الأيام:"
                % (number, name, self.data.shift_label(idx),
                   "\nالحالي: " + current if current else ""),
                rows)
            return True
        if action == "todaymanual":
            views[str(chat_id)] = {"mode": "today", "number": number,
                                   "page": view.get("page", 0)}
            self.save_settings()
            self.states[chat_id] = {
                "step": "today_manual_start", "idx": idx,
                "number": number, "name": name, "day": today.day,
                "absent_key": key, "absent_code": code,
                "absent_stamp": stamp}
            self.send(chat_id, self._manual_start_prompt(number, name),
                      buttons=[[("✖ إلغاء", "cancel")]])
            return True
        if action == "night":
            views[str(chat_id)] = {"mode": "night", "number": number,
                                   "page": view.get("page", 0)}
            self.save_settings()
            self.edit_inline(
                chat_id, message_id,
                "🌙 %d — %s عمل ليلاً، متى انتهى فجراً؟\n"
                "سيرتاح 12 ساعة ويداوم عصراً بنفس الرقم."
                % (number, name),
                [[("4 فجراً", "%s:nightset:%d:0400" % (base, number)),
                  ("5 فجراً", "%s:nightset:%d:0500" % (base, number)),
                  ("6 فجراً", "%s:nightset:%d:0600" % (base, number))],
                 [("وقت آخر", "%s:nightother:%d" % (base, number))],
                 [("رجوع", "%s:back" % base)]])
            return True
        if action == "nightother":
            views[str(chat_id)] = {"mode": "night", "number": number,
                                   "page": view.get("page", 0)}
            self.save_settings()
            self.states[chat_id] = {
                "step": "night_time", "idx": idx, "number": number,
                "name": name, "day": today.day,
                "absent_key": key, "absent_code": code,
                "absent_stamp": stamp}
            self.send(chat_id,
                      "🌙 %d — %s: اكتب وقت انتهاء عمله الليلي فجراً "
                      "بالساعة والدقائق، مثل 6:30 أو ٦:٣٠:"
                      % (number, name),
                      buttons=[[("✖ إلغاء", "cancel")]])
            return True
        if action == "remove":
            views[str(chat_id)] = {"mode": "confirm", "number": number,
                                   "page": view.get("page", 0)}
            self.save_settings()
            self.edit_inline(
                chat_id, message_id,
                "تأكيد إزالة %d — %s من الكشف إلى قسم المزالين؟ "
                "يمكن استرجاعه لاحقاً." % (number, name),
                [[("✔ تأكيد الإزالة",
                   "%s:remove_yes:%d" % (base, number))],
                 [("رجوع", "%s:back" % base)]])
            return True
        done_action = ""
        confirm = ""
        if action == "absent":
            emp = self.data.employees[idx]
            self.data.set_status(emp, today.day, "غائب", source=source,
                                 number=number, time_text=time_text)
            done_action = "غياب"
            confirm = "سُجّل %d — %s غائباً اليوم ✓" % (number, name)
        elif re.fullmatch(r"setshift\d+", action):
            value = int(action[len("setshift"):])
            if not self.data.valid_shift(value, allow_archived=False):
                return True
            if self.data.shift_of(idx) is not None:
                views[str(chat_id)] = {"mode": "shift",
                                       "number": number,
                                       "page": view.get("page", 0)}
                self.save_settings()
                self.edit_inline(
                    chat_id, message_id,
                    "%d — %s\nشفته الحالي: %s\nيصير %s من اليوم "
                    "أم من بكرة؟"
                    % (number, name, self.data.shift_label(idx),
                       self.data.shift_name(value)),
                    [[("من اليوم",
                       "%s:setshift%dtoday:%d" % (base, value, number)),
                      ("من بكرة",
                       "%s:setshift%dtomorrow:%d"
                       % (base, value, number))],
                     [("رجوع", "%s:back" % base)]])
                return True
            self.assign_shift(idx, value, by=supervisor)
            self.data.log(
                "تغيير شفت رقم %d — %s إلى %s من إشعار لم يحضر"
                % (number, name, self.data.shift_name(value)),
                source=source)
            done_action = ("تغيير شفته إلى %s"
                           % (self.data.shift_name(value)))
            confirm = ("حُفظ: رقم %d — %s صار %s ✓"
                       % (number, name,
                          self.data.shift_name(value)))
        elif re.fullmatch(r"setshift\d+(today|tomorrow)", action):
            value = int(re.match(r"setshift(\d+)", action).group(1))
            if not self.data.valid_shift(value, allow_archived=False):
                return True
            label = self.data.shift_name(value)
            if action.endswith("tomorrow"):
                eff = today + datetime.timedelta(days=1)
                self.data.set_pending_shift(idx, value, by=source,
                                            effective=eff)
                self.data.log(
                    "تغيير شفت رقم %d — %s إلى %s يسري من بكرة "
                    "%d/%d من إشعار لم يحضر، واليوم على شفته القديم"
                    % (number, name, label, eff.day, eff.month),
                    source=source)
                done_action = "تغيير شفته إلى %s من بكرة" % label
                confirm = ("حُفظ: رقم %d — %s يصير %s من بكرة "
                           "%d/%d ✓ واليوم على شفته القديم"
                           % (number, name, label, eff.day, eff.month))
            else:
                self.assign_shift(idx, value, by=supervisor)
                self.data.log(
                    "تغيير شفت رقم %d — %s إلى %s من اليوم من "
                    "إشعار لم يحضر" % (number, name, label),
                    source=source)
                done_action = "تغيير شفته إلى %s من اليوم" % label
                confirm = ("حُفظ: رقم %d — %s صار %s من اليوم ✓"
                           % (number, name, label))
        elif action in ("todayone", "todaytwo") or \
                re.fullmatch(r"todayshift\d+", action):
            if action.startswith("todayshift"):
                record = self.data.set_day_schedule(
                    idx, today.day, "shift", by=supervisor,
                    source=source,
                    shift_id=int(action[len("todayshift"):]))
            else:
                record = self.data.set_day_schedule(
                    idx, today.day,
                    "one" if action == "todayone" else "two",
                    by=supervisor, source=source)
            if record is None:
                return True
            done_action = day_schedule_text(record)
            confirm = ("ضُبط دوام %d — %s: %s"
                       % (number, name, day_schedule_text(record)))
        elif action == "todaycancel":
            cancelled = self.data.cancel_today_schedule(
                idx, today.day, source=source)
            done_action = "إلغاء دوام اليوم والرجوع للشفت الأصلي"
            confirm = ("أُلغي دوام اليوم لرقم %d — %s، ورجع "
                       "لشفته الأصلي ✓" % (number, name))
        elif action == "nightset":
            end = parse_night_end("%s:%s" % (extra[:2], extra[2:4]))
            if not end:
                return True
            exc = self.data.set_night_exception(
                idx, today.day, end, by=supervisor, source=source)
            done_action = "عمل ليلاً: %s" % night_exception_text(exc)
            confirm = ("🌙 ضُبط دوام %d — %s: %s"
                       % (number, name, night_exception_text(exc)))
        elif action == "remove_yes":
            record = self.data.remove_worker(idx, source=source)
            if record is None:
                self.refresh_absent_alert(key, today)
                return True
            self.data.log(
                "إزالة رقم %d — %s إلى المزالين من إشعار لم يحضر"
                % (number, name), source=source)
            done_action = "إزالة العامل إلى المزالين"
            confirm = ("أُزيل %d — %s من الكشف إلى قسم المزالين ✓ "
                       "ويمكن استرجاعه." % (number, name))
        else:
            return True
        schedule_only = action in ("todayone", "todaytwo",
                                   "nightset", "todaycancel") or \
            bool(re.fullmatch(r"todayshift\d+", action))
        alerts = self.data.absent_alerts()
        entry = alerts.get(key) or {}
        worker = (entry.get("workers") or {}).setdefault(
            str(number), {"name": name})
        if schedule_only and not self._entered(idx, today.day):
            # ضبط الدوام لا يعالج الإشعار ولا يُسجل دخولاً:
            # يبقى بلا معالجة حتى يدخل فعلاً
            worker.pop("handled_by", None)
            worker.pop("action", None)
        else:
            worker["handled_by"] = supervisor
            worker["action"] = done_action
        alerts[key] = entry
        self.data.save_absent_alerts(alerts)
        self.on_change()
        views[str(chat_id)] = {"mode": "list", "page": view.get("page", 0)}
        self.save_settings()
        self.refresh_absent_alert(key, today)
        if schedule_only:
            self._schedule_reply(chat_id, idx, number, name,
                                 today.day, confirm)
        else:
            self.send(chat_id, confirm,
                      buttons=self.main_buttons(chat_id))
        if action in ("todaycancel", "todayone", "todaytwo") or \
                re.fullmatch(r"todayshift\d+", action):
            # رجع لأصليّه أو بدأ دوامه المختار: إن فات موعد
            # إشعار لم يحضر وصل الآن
            self.check_absent_alerts(self._now())
        return True

    # ---- التحضير بالأسماء (أزرار داخل الرسالة، بصلاحية المدير) ----
    NAMES_TITLES = {"in": "تحضير بالأسماء", "out": "خروج بالأسماء",
                    "absent": "غياب بالأسماء"}

    def names_candidates(self, kind, time_text=""):
        """[(idx, number, name)] المعنيون الآن بحسب نوع التحضير."""
        self.data.apply_shifts()
        today = self._today()
        day = today.day
        friday = today.weekday() == 4
        out = []
        employees = self.data.employees
        check_day = day
        if kind == "out" and time_text and int(time_text[:2]) < 6:
            # بعد منتصف الليل الداخلون هم داخلون أمس
            days = period_days(self.data.year, self.data.month)
            if day in days and days.index(day) > 0:
                check_day = days[days.index(day) - 1]
            elif day == 26:
                cur = (self.data.year, self.data.month)
                pm = cur[1] - 1 or 12
                py = cur[0] - (1 if cur[1] == 1 else 0)
                self.data.switch(py, pm)
                try:
                    prev = [(i, emp_number(i), e["name"],
                             self.data.shift_of(i) or 0)
                            for i, e in enumerate(self.data.employees)
                            if e.get("name", "").strip()
                            and self._inside(e, 25)]
                finally:
                    self.data.switch(*cur)
                return prev
        for i, emp in enumerate(employees):
            if not emp.get("name", "").strip():
                continue
            status = emp.get("days", {}).get(str(day), "")
            punches = emp.get("punches", {}).get(str(check_day), {})
            # مجموعة الشفت في الأسماء تتبع دوام اليوم المختار
            periods = self.data.effective_periods(emp, day)
            effective_shift = self.data.shift_of(i) or 0
            if kind == "absent":
                if today_exception_of(emp, day) and not status:
                    now = self._now()
                    if (now.hour * 60 + now.minute
                            < periods[0][0]):
                        continue  # قبل بداية دوامه: لا يظهر غائباً
                if not status:
                    out.append((i, emp_number(i), emp["name"],
                                effective_shift))
            elif kind == "out":
                if self._inside(emp, check_day):
                    out.append((i, emp_number(i), emp["name"],
                                effective_shift))
            else:  # دخول: من لم يدخل بعد أو لم يدخل فترته الثانية
                absences = shift_absences_of(emp, day)
                if status in ("حاضر", "سكليف", "إجازة",
                              "إجازة أسبوعية"):
                    continue
                if status == "غائب" and not (
                        "morning" in absences
                        and "evening" not in absences):
                    continue  # غائب صباحي فقط: دخول العصرية متاح
                if self._inside(emp, day):
                    continue
                if not self.data._punch_available(emp, day, "in"):
                    continue
                out.append((i, emp_number(i), emp["name"],
                            effective_shift))
        return out

    @staticmethod
    def _inside(emp, day):
        events = Data._punch_events(
            emp.get("punches", {}).get(str(day), {}))
        return bool(events and events[-1][0] == "in")

    def names_keyboard(self, state):
        candidates = state["candidates"]
        selected = state["selected"]
        page = state["page"]
        pages = max(1, (len(candidates) + 9) // 10)
        page = min(page, pages - 1)
        state["page"] = page
        chunk = candidates[page * 10:(page + 1) * 10]
        rows = []
        for j in range(0, len(chunk), 2):
            row = []
            for idx, number, name, _sh in chunk[j:j + 2]:
                mark = "✓ " if number in selected else ""
                row.append(("%s%d %s" % (mark, number, name),
                            "names:t:%d" % number))
            rows.append(row)
        nav = []
        if page > 0:
            nav.append(("السابق", "names:page:%d" % (page - 1)))
        if page < pages - 1:
            nav.append(("التالي", "names:page:%d" % (page + 1)))
        if nav:
            rows.append(nav)
        verb = {"in": "تحضير", "out": "خروج", "absent": "غياب"}[state["kind"]]
        rows.append([("تم — %s المختارين (%d)" % (verb, len(selected)),
                      "names:done")])
        if state["kind"] == "in":
            rows.append([("رجوع", "names:back"),
                         ("إلغاء", "names:cancel")])
        else:
            rows.append([("إلغاء", "names:cancel")])
        return rows

    def shift_groups_list(self):
        return [(d["id"], d["name"])
                for d in self.data.shift_defs()] + \
            [(0, "لم يُحدد شفته")]

    def names_shift_keyboard(self, state):
        rows = []
        for value, label in self.shift_groups_list():
            count = sum(1 for c in state["all_candidates"]
                        if c[3] == value)
            if value == 0 and not count:
                continue
            rows.append([("%s (%d)" % (label, count),
                          "names:shift:%d" % value)])
        rows.append([("إلغاء", "names:cancel")])
        return rows

    def names_shift_text(self, state):
        return ("تحضير بالأسماء — اختر الشفت أولاً\n"
                "المختارون حتى الآن: %d\n"
                "المعنيون ممن لم يدخلوا بعد: %d"
                % (len(state["selected"]),
                   len(state["all_candidates"])))

    def names_text(self, state):
        candidates = state["candidates"]
        pages = max(1, (len(candidates) + 9) // 10)
        hint = {"in": "اختر من حضر", "out": "اختر من خرج",
                "absent": "اختر الغائبين"}[state["kind"]]
        group = ""
        if state["kind"] == "in" and state.get("shift_filter") is not None:
            group = " — " + dict(
                self.shift_groups_list()).get(
                    state["shift_filter"], "")
        return ("%s%s — %s ثم اضغط تم\nالمختارون حتى الآن: %d"
                "\nالدفعة %d من %d — المعنيون %d"
                % (self.NAMES_TITLES[state["kind"]], group, hint,
                   len(state["selected"]), state["page"] + 1, pages,
                   len(candidates)))

    def start_names(self, chat_id, kind, time_text=""):
        candidates = self.names_candidates(kind, time_text)
        if not candidates:
            empty = {"in": "لا عامل بانتظار الدخول الآن.",
                     "out": "لا عمال داخلين الآن.",
                     "absent": "لا عامل بلا تحضير الآن."}[kind]
            self.send(chat_id, empty, buttons=self.main_buttons(chat_id))
            return
        state = {"step": "names_pick", "kind": kind,
                 "candidates": candidates, "selected": [], "page": 0,
                 "all_candidates": candidates, "shift_filter": None}
        self.states[chat_id] = state
        def _sent(message_id):
            if self.states.get(chat_id) is state:
                state["message_id"] = message_id
        if kind == "in":
            state["candidates"] = []
            self.send_inline(chat_id, self.names_shift_text(state),
                             self.names_shift_keyboard(state),
                             on_sent=_sent)
        else:
            self.send_inline(chat_id, self.names_text(state),
                             self.names_keyboard(state), on_sent=_sent)

    def ask_names_shift(self, chat_id, state, message_id):
        """سؤال شفت كل مختار لم يُحدد شفته قبل تسجيل الدخول."""
        pending = state.get("shift_pending") or []
        if not pending:
            self.finish_names(chat_id, state, message_id,
                              state.get("done_time", ""))
            return
        idx, number, name, _sh = pending[0]
        self.edit_inline(
            chat_id, message_id,
            "%d — %s: لم يُحدد شفته بعد. اختر شفته ليُسجل دخوله:"
            % (number, name),
            [[(d["name"], "names:setshift:%d" % d["id"])
              for d in self.data.shift_defs()[i:i + 2]]
             for i in range(0, len(self.data.shift_defs()), 2)] +
            [[("إلغاء", "names:cancel")]])

    def _bulk_punch(self, numbers, kind, day, time_text, supervisor):
        """دخول/خروج جماعي: Batch ببيانات قبل سجل وtry/finally،
        والمرفوض بسببه الحقيقي مسجلاً في السجل، ولا تم إلا بعد
        قراءة تحقق من القرص لكل عامل. يرجع (done, skipped,
        early) أو None عند فشل الحفظ بعد التراجع."""
        source = "البوت — %s" % supervisor
        today = self._today()
        done, skipped, early, done_idx = [], [], [], []
        self._noon_candidates = []
        snapshot = copy.deepcopy(self.data.employees)
        try:
            with self.data.batch():
                for number in numbers:
                    idx = number - NUMBER_BASE
                    emp = (self.data.employees[idx]
                           if 0 <= idx < len(self.data.employees)
                           else None)
                    if emp is None or not emp.get("name", "").strip():
                        skipped.append("%d (لا يوجد عامل)" % number)
                        continue
                    result = self.data.punch_verified(
                        idx, kind, day, time_text, source=source,
                        date=today)
                    if not result["ok"]:
                        skipped.append("%d %s (%s)"
                                       % (number, emp["name"],
                                          result["reason"]))
                        if kind == "in" and \
                                self.data.noon_return_candidate(
                                    idx, day, time_text):
                            self._noon_candidates.append(number)
                    else:
                        done.append("%d %s %s" % (number, emp["name"],
                                                  result["label"]))
                        done_idx.append((idx, result["day"]))
                        if kind == "out" and self.data.early_exit(
                                idx, result["day"], time_text):
                            early.append((idx, number, result["day"]))
        except SaveError:
            self.data.employees = snapshot
            self.data._set_baseline()
            return None
        same = [(idx, ad, kind, time_text, None)
                for idx, ad in done_idx if ad == day]
        prev = [(idx, ad, kind, time_text, None)
                for idx, ad in done_idx if ad != day]
        if self.data.verify_many_on_disk(same, date=today):
            return None
        if prev and self.data.verify_many_on_disk(
                prev, date=today - datetime.timedelta(days=1)):
            return None
        return done, skipped, early

    def _bulk_status(self, numbers, day, status, time_text, supervisor,
                     skip_existing=True):
        source = "البوت — %s" % supervisor
        today = self._today()
        done, skipped, missing, done_idx = [], [], [], []
        snapshot = copy.deepcopy(self.data.employees)
        try:
            with self.data.batch():
                for number in numbers:
                    idx = number - NUMBER_BASE
                    emp = (self.data.employees[idx]
                           if 0 <= idx < len(self.data.employees)
                           else None)
                    if emp is None or not emp.get("name", "").strip():
                        missing.append(str(number))
                        continue
                    existing = emp.get("days", {}).get(str(day), "")
                    if skip_existing and existing:
                        skipped.append("%d %s (%s)"
                                       % (number, emp["name"], existing))
                        continue
                    self.data.set_status(
                        emp, day, status, source=source,
                        number=number, time_text=time_text)
                    done.append("%d %s" % (number, emp["name"]))
                    done_idx.append(idx)
        except SaveError:
            self.data.employees = snapshot
            self.data._set_baseline()
            return None
        if self.data.verify_many_on_disk(
                [(idx, day, None, None, status) for idx in done_idx],
                date=today):
            return None
        return done, skipped, missing

    # ---- الغياب الجماعي: شفتان يُسأل صباحي أم مسائي واحداً واحداً ----
    def _bulk_absent_start(self, chat_id, numbers, time_text, count=0):
        state = {"step": "bulk_absent_pick", "queue": list(numbers),
                 "done": [], "skipped": [], "count": count,
                 "time_text": time_text}
        self.states[chat_id] = state
        self._bulk_absent_next(chat_id, state)

    def _bulk_absent_finish(self, chat_id, state, cancelled=False):
        today = self._today()
        done, skipped = state.get("done", []), state.get("skipped", [])
        remaining = state.get("queue", [])
        count = state.get("count", 0) + len(done)
        lines = []
        if done:
            lines.append("✓ غياب جماعي يوم %d (%d/%d) الساعة %s:\n%s"
                         % (today.day, today.month, today.year,
                            arabic_clock(state.get("time_text", "")),
                            "\n".join(done)))
        if skipped:
            lines.append("⚠️ لم يُسجل:\n%s" % "\n".join(skipped))
        if cancelled:
            lines.append(
                "أُلغي الغياب الجماعي، وتوقف الباقي دون تسجيل: %s. "
                "ما سُجل قبل الإلغاء باقٍ كما هو أعلاه."
                % ("، ".join(str(n) for n in remaining)
                   if remaining else "لا باقي"))
            self.states.pop(chat_id, None)
            self.send(chat_id, "\n".join(lines),
                      buttons=self.main_buttons(chat_id))
            return
        lines.append("المجموع %d. أرسل أرقاماً أخرى أو «✔ انتهاء»."
                     % count)
        self.states[chat_id] = {"step": "bulk_kind", "kind": "absent",
                                "count": count}
        self.send(chat_id, "\n".join(lines),
                  buttons=[[("✔ انتهاء", "finish")]])

    def _bulk_absent_next(self, chat_id, state):
        """معالجة الأرقام بترتيبها: الشفت الواحد يُغيَّب كاملاً
        مباشرة، والشفتان يقف عنده السؤال ثم ينتقل للتالي."""
        supervisor = self.sup_name(chat_id)
        source = "البوت — %s" % supervisor
        today = self._today()
        day = today.day
        time_text = state.get("time_text", "")
        # دفعة متتالية من الشفت الواحد/المرفوض تُحفظ مرة واحدة
        # وتُتحقق من القرص، ولا تم قبل ذلك
        batch_done = []
        # أول رقم شفتان: السؤال مباشرة بلا فتح دفعة، فلا يحجبه
        # علم حفظ متسخ من فشل سابق ولا يُسجل شيء قبل الاختيار
        first = state["queue"][0] if state["queue"] else None
        if first is not None:
            fidx = first - NUMBER_BASE
            femp = (self.data.employees[fidx]
                    if 0 <= fidx < len(self.data.employees) else None)
            if femp is not None and femp.get("name", "").strip() and \
                    self.data.absence_plan(fidx, day)[0] == "two":
                number = first
                emp = femp
                self.states[chat_id] = state
                self.send_inline(
                    chat_id,
                    "%d — %s: %s، غياب الشفت الصباحي أم "
                    "المسائي؟\nاختر، ثم ننتقل للعامل الذي بعده. "
                    "الباقي في هذه الرسالة: %d."
                    % (number, emp["name"],
                       self.data.shift_label(fidx),
                       len(state["queue"])),
                    [[("غياب الشفت الصباحي",
                       "bulkabs:morning:%d" % number),
                      ("غياب الشفت المسائي",
                       "bulkabs:evening:%d" % number)],
                     [("✖ إلغاء", "bulkabs:cancel")]])
                return
        snapshot = copy.deepcopy(self.data.employees)
        try:
            with self.data.batch():
                while state["queue"]:
                    number = state["queue"][0]
                    idx = number - NUMBER_BASE
                    emp = (self.data.employees[idx]
                           if 0 <= idx < len(self.data.employees)
                           else None)
                    if emp is None or not emp.get("name", "").strip():
                        state["skipped"].append(
                            "%d (لا يوجد عامل)" % number)
                        state["queue"].pop(0)
                        continue
                    plan, reason = self.data.absence_plan(idx, day)
                    if plan == "two":
                        break
                    state["queue"].pop(0)
                    if plan == "reject":
                        state["skipped"].append(
                            "%d %s (%s)" % (number, emp["name"], reason))
                        self.data.log(
                            "رفض غياب رقم %d — %s — يوم %d (%d/%d): %s"
                            % (number, emp["name"], day, today.month,
                               today.year, reason), source=source)
                        continue
                    self.data.set_status(
                        emp, day, "غائب", source=source,
                        number=number, time_text=time_text)
                    batch_done.append(idx)
                    state["done"].append(
                        "%d %s غائب شفته كاملاً" % (number, emp["name"]))
        except SaveError:
            self.data.employees = snapshot
            self.data._set_baseline()
            # ما قبل هذه الدفعة محفوظ ومؤكد، وهذه لم تُحفظ
            state["done"] = state["done"][:len(state["done"])
                                          - len(batch_done)]
            self.states[chat_id] = {"step": "bulk_kind",
                                    "kind": "absent",
                                    "count": state.get("count", 0)
                                    + len(state["done"])}
            self.send(chat_id,
                      "⚠️ لم يُحفظ الغياب الجماعي، أعد إرسال الأرقام. "
                      "ما سُجل قبلها باقٍ: %d عاملاً."
                      % len(state["done"]),
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        if batch_done and self.data.verify_many_on_disk(
                [(idx, day, None, None, "غائب") for idx in batch_done],
                date=today):
            self.states[chat_id] = {"step": "bulk_kind",
                                    "kind": "absent",
                                    "count": state.get("count", 0)}
            self.send(chat_id,
                      "⚠️ لم يُحفظ الغياب الجماعي على القرص، أعد "
                      "الإرسال. لم يُسجل شيء من هذه الدفعة.",
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        if batch_done:
            self.on_change()
        if not state["queue"]:
            self._bulk_absent_finish(chat_id, state)
            return
        number = state["queue"][0]
        idx = number - NUMBER_BASE
        emp = self.data.employees[idx]
        remaining = len(state["queue"])
        self.states[chat_id] = state
        self.send_inline(
            chat_id,
            "%d — %s: %s، غياب الشفت الصباحي أم المسائي؟\n"
            "اختر، ثم ننتقل للعامل الذي بعده. الباقي في هذه "
            "الرسالة: %d." % (number, emp["name"],
                              self.data.shift_label(idx), remaining),
            [[("غياب الشفت الصباحي", "bulkabs:morning:%d" % number),
              ("غياب الشفت المسائي", "bulkabs:evening:%d" % number)],
             [("✖ إلغاء", "bulkabs:cancel")]])

    def _bulk_absent_choose(self, chat_id, state, which, time_text,
                            confirmed=False):
        number = state["queue"][0]
        idx = number - NUMBER_BASE
        emp = self.data.employees[idx]
        today = self._today()
        day = today.day
        supervisor = self.sup_name(chat_id)
        source = "البوت — %s" % supervisor
        # وقت الاختيار هو وقت التسجيل إن تأخر المشرف في الرد
        record_time = time_text or state.get("time_text", "")
        entry_slot = "in1" if which == "morning" else "in2"
        entry_time = emp.get("punches", {}).get(
            str(day), {}).get(entry_slot)
        if entry_time and not confirmed:
            # دخل في هذا الشفت: لا رفض، بل تأكيد صريح بوقته
            label = "الصباحي" if which == "morning" else "المسائي"
            self.states[chat_id] = state
            self.send_inline(
                chat_id,
                "%d — %s: سُجل دخوله %s، هل لم يحضر فعلاً "
                "ويُلغى دخوله ويُسجل غياباً %s؟"
                % (number, emp["name"], arabic_clock(entry_time),
                   "صباحياً" if which == "morning" else "مسائياً"),
                [[("✔ نعم، لم يحضر: ألغِ دخوله وغيّبه %s" % label,
                   "bulkabs:confirm:%s:%d" % (which, number))],
                 [("لا، أبقِ دخوله كما هو",
                   "bulkabs:skip:%d" % number)],
                 [("✖ إلغاء", "bulkabs:cancel")]])
            return
        reason = ("" if confirmed else
                  self.data.shift_absence_reject(idx, day, which))
        state["queue"].pop(0)
        if reason:
            state["skipped"].append(
                "%d %s (%s)" % (number, emp["name"], reason))
            self.data.log(
                "رفض غياب رقم %d — %s — يوم %d (%d/%d): %s"
                % (number, emp["name"], day, today.month, today.year,
                   reason), source=source)
            self._bulk_absent_next(chat_id, state)
            return
        snapshot = copy.deepcopy(self.data.employees)
        try:
            if confirmed:
                result = self.data.edit_shift_absence(
                    idx, day, which, source=source,
                    time_text=record_time, date=today)
                label = result["label"] + " — " + result["status"]
            else:
                label = self.data.mark_shift_absence(
                    idx, day, which, source=source,
                    time_text=record_time)
        except SaveError:
            self.data.employees = snapshot
            self.data._set_baseline()
            self.states[chat_id] = {
                "step": "bulk_kind", "kind": "absent",
                "count": state.get("count", 0) + len(state["done"])}
            self.send(chat_id,
                      "⚠️ لم يُحفظ غياب %d — %s، أعد الإرسال. "
                      "ما سُجل قبله باقٍ: %d عاملاً."
                      % (number, emp["name"], len(state["done"])),
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        if label is None or not self.data.verify_shift_absence_on_disk(
                idx, day, which, date=today):
            self.states[chat_id] = {
                "step": "bulk_kind", "kind": "absent",
                "count": state.get("count", 0) + len(state["done"])}
            self.send(chat_id,
                      "⚠️ لم يُحفظ غياب %d — %s على القرص، أعد "
                      "الإرسال." % (number, emp["name"]),
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        state["done"].append("%d %s %s" % (number, emp["name"], label))
        self.on_change()
        self._bulk_absent_next(chat_id, state)


    def finish_names(self, chat_id, state, message_id, time_text):
        kind = state["kind"]
        selected = list(state["selected"])
        self.states.pop(chat_id, None)
        if not selected:
            self.edit_inline(chat_id, message_id,
                             "لم تختر عاملاً، لم يُسجل شيء.", [])
            return
        supervisor = self.settings.get("names", {}).get(
            str(chat_id), "مشرف")
        source = "البوت — %s" % supervisor
        today = self._today()
        day = today.day
        done, skipped, early, done_idx = [], [], [], []
        valid = {number for _, number, _, _sh in
                 self.names_candidates(kind, time_text)}
        snapshot = copy.deepcopy(self.data.employees)
        try:
            with self.data.batch():
                for number in selected:
                    idx = next((i for i, e in enumerate(
                        self.data.employees)
                        if emp_number(i) == number
                        and e.get("name", "").strip()), None)
                    if idx is None:
                        skipped.append("%d (لا يوجد عامل)" % number)
                        continue
                    emp = self.data.employees[idx]
                    if number not in valid:
                        reason = (self.data.reject_reason(idx, kind, day)
                                  if kind in ("in", "out") else
                                  "محضّر من قبل: %s" % emp.get(
                                      "days", {}).get(str(day), ""))
                        skipped.append("%d %s (%s)"
                                       % (number, emp["name"], reason))
                        if kind in ("in", "out"):
                            self.data.log_rejection(
                                idx, kind, day, reason, source)
                        continue
                    if kind == "absent":
                        self.data.set_status(
                            emp, day, "غائب", source=source,
                            number=number, time_text=time_text)
                        done.append("%d %s غائب" % (number, emp["name"]))
                        done_idx.append(idx)
                    else:
                        result = self.data.punch_verified(
                            idx, kind, day, time_text, source=source,
                            date=today)
                        if not result["ok"]:
                            skipped.append("%d %s (%s)"
                                           % (number, emp["name"],
                                              result["reason"]))
                        else:
                            done.append("%d %s %s"
                                        % (number, emp["name"],
                                           result["label"]))
                            done_idx.append(idx)
                            if kind == "out" and self.data.early_exit(
                                    idx, result["day"], time_text):
                                early.append((idx, number,
                                              result["day"]))
        except SaveError:
            self.data.employees = snapshot
            self.data._set_baseline()
            self.send(chat_id,
                      "⚠️ لم يُحفظ التحضير بالأسماء، أعد الإرسال. "
                      "لم يُسجل شيء.",
                      buttons=self.main_buttons(chat_id))
            self.delete_inline(chat_id, message_id)
            return
        # قراءة تحقق من القرص لكل من قيل عنه تم
        unverified = self.data.verify_many_on_disk(
            [(idx, day, None, None, "غائب") if kind == "absent"
             else (idx, day, kind, time_text, None)
             for idx in done_idx], date=today)
        if unverified:
            self.send(chat_id,
                      "⚠️ لم يُحفظ تحضير أرقام %s على القرص، "
                      "أعد إرسالها. الباقي محفوظ ومؤكد."
                      % "، ".join(str(n) for n in unverified),
                      buttons=self.main_buttons(chat_id))
            self.delete_inline(chat_id, message_id)
            return
        self.on_change()
        verb = {"in": "دخول", "out": "خروج", "absent": "غياب"}[kind]
        lines = ["سُجّل %s %d عمال — يوم %d (%d/%d) — الساعة %s"
                 % (verb, len(done), day, today.month, today.year,
                    time_text)]
        lines += done
        if skipped:
            lines.append("لم يُسجل:")
            lines += skipped
        self.send(chat_id, "\n".join(lines),
                  buttons=self.main_buttons(chat_id))
        self.delete_inline(chat_id, message_id)
        if early:
            self.states[chat_id] = {"step": "exit_reason",
                                    "queue": early, "back": "names",
                                    "count": len(done)}
            idx, number, eday = early[0]
            self.send(chat_id,
                      "%d — %s خرج قبل انتهاء دوامه، ما السبب؟ اكتبه "
                      "وسيُحفظ في ملف العامل:"
                      % (number, self.data.employees[idx].get("name", "")))

    def sup_name(self, chat_id):
        if self.is_manager(chat_id):
            return self.settings.get("names", {}).get(
                str(chat_id)) or "المدير"
        return self.settings.get("names", {}).get(str(chat_id), "مشرف")

    def main_buttons(self, chat_id=None):
        """كيبورد البوت بعد اعتماد تلخيص الأزرار في صفحة الحضور
        (3.18): زر «📱 صفحة الحضور» وحده للمشرف، وللمدير وحده
        يضاف «👑 المشرفون» لأن منح/سحب الصلاحيات لا بديل له في
        الصفحة وطلبات المشرفين المعلقة داخل شاشته. كل بقية
        المميزات في الصفحة: الجماعي والأسماء ولم يحضروا ومن لم
        يخرج والملخص والمخالفات موجودة فيها، وتُنقل إليها
        تحضير يوم معين وتعديل تحضير عامل ودوام اليوم الاستثنائي
        وتغيير شفت عامل وإضافة عامل."""
        rows = []
        if self.has_webapp(chat_id):
            rows.append([("📱 صفحة الحضور", "webapp")])
        if self.is_manager(chat_id):
            rows.append([("👑 المشرفون", "admin_supervisors")])
        return rows

    def _page_redirect(self, chat_id, what=""):
        """زر ملغي من الكيبورد: توجيه صريح لصفحة الحضور بدل
        إعادة إظهار لوحته القديمة."""
        self.states.pop(chat_id, None)
        self.send(chat_id,
                  "%sصارت في «📱 صفحة الحضور» داخل تلقرام، "
                  "اضغط زرها في الكيبورد."
                  % (what + " " if what else ""),
                  buttons=self.main_buttons(chat_id))

    def names_buttons(self):
        """القائمة الفرعية لمجموعة الأسماء كاملة."""
        return [[("تحضير بالأسماء", "names_in"),
                 ("خروج بالأسماء", "names_out")],
                [("غياب بالأسماء", "names_absent")]]

    def violations_buttons(self):
        """قائمة «مخالفات»: إنذار، مخالفة، خصم، تقرير المخالفات."""
        return [[("إنذار", "violations_warning"),
                 ("مخالفة", "violations_violation")],
                [("خصم", "violations_deduction"),
                 ("تقرير المخالفات", "violations_report")]]

    def push_buttons_silent(self, exclude=None):
        """تحديث أزرار كل مشرف مرتبط برسالة صامتة بلا إشعار."""
        targets = list(self.settings.get("supervisors", []))
        manager = self.settings.get("manager_id")
        if manager and manager not in targets:
            targets.append(manager)
        for chat_id in targets:
            if chat_id == exclude:
                continue
            self._push_one_silent(chat_id)


    # ---- إدارة المدير من البوت نفسه ----
    def _admin_log(self, action):
        self.data.log(action, source="البوت — المدير")

    def _push_one_silent(self, chat_id):
        # لوحة جديدة صامتاً ثم حذف الرسالة فوراً: تبقى الأزرار
        # دون أي رسالة تحديث ظاهرة في محادثة المشرف
        self.send(
            chat_id, "حُدّثت الأزرار",
            buttons=self.main_buttons(chat_id), silent=True,
            on_sent=lambda mid: self.delete_inline(chat_id, mid)
            if mid else None)  # فشل الحذف لا يعني إعادة الإرسال

    def admin_supervisors(self, chat_id, note=""):
        supervisors = list(self.settings.get("supervisors", []))
        self.states[chat_id] = {"step": "admin_sup_list"}
        lines = ["👑 المشرفون المرتبطون: %d" % len(supervisors),
                 "اختر مشرفاً برقمه في القائمة:"]
        rows = []
        for i, target in enumerate(supervisors, 1):
            granted = self.has_bulk(target)
            crown = " 👑 المدير" if self.is_manager(target) else ""
            label = "%d. %s%s — %s%s" % (
                i, self.sup_name(target), crown,
                "✓ تحضير كامل" if granted else "عادي",
                " + ✓ بالأسماء" if self.has_names(target)
                and not self.is_manager(target) else "")
            if self.has_webapp(target) and not self.is_manager(target):
                label += " + ✓ صفحة الحضور"
            lines.append(label)
            rows.append([(label, "admin_sup:%d" % i)])
        if not supervisors:
            lines.append("لا مشرفين مرتبطين بعد.")
        pending = len(self.settings.get("pending_supervisors", []))
        rows.append([("📥 طلبات معلقة (%d)" % pending
                      if pending else "📥 طلبات معلقة",
                      "admin_pending")])
        if note:
            lines.insert(0, note)
        self.send(chat_id, "\n".join(lines), buttons=rows)

    def admin_sup_detail(self, chat_id, target, note=""):
        if target not in self.settings.get("supervisors", []):
            self.admin_supervisors(chat_id, "هذا المشرف لم يعد مرتبطاً.")
            return
        self.states[chat_id] = {"step": "admin_sup_detail",
                                "target": target}
        granted = target in self.settings.get("bulk_permission", [])
        names_granted = target in self.settings.get(
            "names_permission", [])
        webapp_granted = self.has_webapp(target)
        lines = []
        if note:
            lines.append(note)
        lines.append("👑 %s — %s" % (self.sup_name(target), target))
        if self.is_manager(target):
            lines.append("هذا أنت، المدير: صلاحية التحضير الكامل "
                         "والتحضير بالأسماء وصفحة الحضور دائماً، "
                         "ولا يُلغى ربطك من هنا.")
            rows = [[("↩ رجوع للمشرفين", "admin_back_sup")]]
        else:
            lines.append("صلاحية التحضير الكامل: %s"
                         % ("✓ ممنوحة" if granted else "غير ممنوحة"))
            lines.append("صلاحية التحضير بالأسماء: %s"
                         % ("✓ ممنوحة" if names_granted else "غير ممنوحة"))
            lines.append("صلاحية صفحة الحضور: %s"
                         % ("✓ ممنوحة" if webapp_granted else "غير ممنوحة"))
            rows = [[(("🚫 سحب صلاحية التحضير الكامل" if granted
                       else "✅ منح صلاحية التحضير الكامل"),
                      "admin_toggle_bulk")],
                    [(("🚫 سحب صلاحية التحضير بالأسماء" if names_granted
                       else "✅ منح صلاحية التحضير بالأسماء"),
                      "admin_toggle_names")],
                    [((("🚫 سحب صلاحية صفحة الحضور" if webapp_granted
                        else "✅ منح صلاحية صفحة الحضور")),
                      "admin_toggle_webapp")],
                    [("🔌 إلغاء الربط", "admin_unlink")],
                    [("↩ رجوع للمشرفين", "admin_back_sup")]]
        self.send(chat_id, "\n".join(lines), buttons=rows)

    def admin_pending(self, chat_id, note=""):
        pending = list(self.settings.get("pending_supervisors", []))
        self.states[chat_id] = {"step": "admin_pending_list"}
        lines = ["📥 طلبات مشرفين معلقة: %d" % len(pending)]
        rows = []
        for i, request in enumerate(pending, 1):
            label = "%d. %s — %s" % (i, request.get("name", "مشرف"),
                                      request.get("date", ""))
            lines.append(label)
            rows.append([(label, "admin_req:%d" % i)])
        if not pending:
            lines.append("لا طلبات معلقة.")
        else:
            lines.append("اختر طلباً برقمه في القائمة:")
        if note:
            lines.insert(0, note)
        self.send(chat_id, "\n".join(lines), buttons=rows)

    def admin_pending_detail(self, chat_id, target, note=""):
        pending = self.settings.get("pending_supervisors", [])
        request = next((r for r in pending
                        if r.get("chat_id") == target), None)
        if request is None:
            self.admin_pending(chat_id, "هذا الطلب لم يعد موجوداً.")
            return
        self.states[chat_id] = {"step": "admin_pending_detail",
                                "target": target}
        lines = []
        if note:
            lines.append(note)
        lines.append("📥 طلب ربط مشرف: %s — %s"
                     % (request.get("name", "مشرف"),
                        request.get("date", "")))
        self.send(chat_id, "\n".join(lines), buttons=[
            [("✅ موافقة", "admin_approve"), ("❌ رفض", "admin_reject")],
            [("↩ رجوع للطلبات", "admin_back_pending")]])

    def handle_admin(self, chat_id, text, state):
        """يرجع True إن عولج النص إدارةً. المدير وحده يصل هنا."""
        step = (state or {}).get("step", "")
        if text in ("المشرفون", "رجوع للمشرفين"):
            self.admin_supervisors(chat_id)
            return True
        if text.startswith("طلبات معلقة") or text == "رجوع للطلبات":
            self.admin_pending(chat_id)
            return True
        if step == "admin_sup_list":
            match = re.match(r"^(\d+)", text)
            supervisors = self.settings.get("supervisors", [])
            if match and 1 <= int(match.group(1)) <= len(supervisors):
                self.admin_sup_detail(
                    chat_id, supervisors[int(match.group(1)) - 1])
            else:
                self.admin_supervisors(
                    chat_id, "اختر رقم مشرف من القائمة.")
            return True
        if step == "admin_pending_list":
            match = re.match(r"^(\d+)", text)
            pending = self.settings.get("pending_supervisors", [])
            if match and 1 <= int(match.group(1)) <= len(pending):
                self.admin_pending_detail(
                    chat_id, pending[int(match.group(1)) - 1].get("chat_id"))
            else:
                self.admin_pending(chat_id, "اختر رقم طلب من القائمة.")
            return True
        if step == "admin_sup_detail":
            target = state.get("target")
            if "صلاحية التحضير بالأسماء" in text and \
                    not self.is_manager(target):
                granted = self.settings.setdefault("names_permission", [])
                if target in granted:
                    granted.remove(target)
                    action = "سحب"
                else:
                    granted.append(target)
                    action = "منح"
                self.save_settings()
                self._admin_log("%s صلاحية التحضير بالأسماء للمشرف %s"
                                % (action, self.sup_name(target)))
                self._push_one_silent(target)
                self.admin_sup_detail(
                    chat_id, target,
                    "%s صلاحية التحضير بالأسماء ✓ وحُدّثت أزراره صامتاً."
                    % action)
                return True
            if "صلاحية صفحة الحضور" in text and \
                    not self.is_manager(target):
                if self.has_webapp(target):
                    self.revoke_webapp(target)
                    action = "سحب"
                else:
                    self.grant_webapp(target)
                    action = "منح"
                self.save_settings()
                self._admin_log("%s صلاحية صفحة الحضور للمشرف %s"
                                % (action, self.sup_name(target)))
                self._push_one_silent(target)
                self.admin_sup_detail(
                    chat_id, target,
                    "%s صلاحية صفحة الحضور ✓ وحُدّثت أزراره صامتاً."
                    % action)
                return True
            if "صلاحية التحضير الكامل" in text and \
                    not self.is_manager(target):
                granted = self.settings.setdefault("bulk_permission", [])
                if target in granted:
                    granted.remove(target)
                    action = "سحب"
                else:
                    granted.append(target)
                    action = "منح"
                self.save_settings()
                self._admin_log("%s صلاحية التحضير الكامل للمشرف %s"
                                % (action, self.sup_name(target)))
                self._push_one_silent(target)
                self.admin_sup_detail(
                    chat_id, target,
                    "%s صلاحية التحضير الكامل ✓ وحُدّثت أزراره صامتاً."
                    % action)
                return True
            if text == "إلغاء الربط" and not self.is_manager(target):
                self.states[chat_id] = {"step": "admin_unlink_confirm",
                                        "target": target}
                self.send(chat_id,
                          "تأكيد إلغاء ربط المشرف %s؟ لن يستطيع التحضير "
                          "بعدها إلا بطلب جديد وموافقتك."
                          % self.sup_name(target),
                          buttons=[[("✔ تأكيد إلغاء الربط",
                                     "admin_unlink_yes")],
                                   [("✖ إلغاء", "admin_unlink_no")]])
                return True
            self.admin_sup_detail(chat_id, target)
            return True
        if step == "admin_unlink_confirm":
            target = state.get("target")
            if text == "تأكيد إلغاء الربط":
                label = self.sup_name(target)
                self.settings["supervisors"] = [
                    c for c in self.settings.get("supervisors", [])
                    if c != target]
                self.settings["bulk_permission"] = [
                    c for c in self.settings.get("bulk_permission", [])
                    if c != target]
                self.settings["names_permission"] = [
                    c for c in self.settings.get("names_permission", [])
                    if c != target]
                self.settings["webapp_permission"] = [
                    c for c in self.settings.get("webapp_permission", [])
                    if c != target]
                self.settings["webapp_revoked"] = [
                    c for c in self.settings.get("webapp_revoked", [])
                    if c != target]
                self.settings.get("names", {}).pop(str(target), None)
                self.save_settings()
                self._admin_log("إلغاء ربط مشرف %s" % label)
                self.send(target, "أُلغي ربطك مشرفاً من المدير.")
                self.admin_supervisors(
                    chat_id, "أُلغي ربط %s ✓" % label)
                return True
            self.admin_sup_detail(chat_id, target, "لم يُلغَ الربط.")
            return True
        if step == "admin_pending_detail":
            target = state.get("target")
            pending = self.settings.get("pending_supervisors", [])
            request = next((r for r in pending
                            if r.get("chat_id") == target), None)
            if request is None:
                self.admin_pending(chat_id, "هذا الطلب لم يعد موجوداً.")
                return True
            if text == "موافقة":
                pending.remove(request)
                self.settings["pending_supervisors"] = pending
                if target not in self.settings.setdefault(
                        "supervisors", []):
                    self.settings["supervisors"].append(target)
                self.settings.setdefault("names", {})[str(target)] = \
                    request.get("name", "مشرف")
                self.grant_webapp(target)
                self.save_settings()
                self._admin_log("موافقة المدير على مشرف %s"
                                % request.get("name", "مشرف"))
                self.send(target,
                          "وافق المدير على ربطك مشرفاً على كشف الأجانب "
                          "(الإصدار الثاني).\nكل التحضير في "
                          "«📱 صفحة الحضور» داخل تلقرام، اضغط "
                          "زرها في الكيبورد:",
                          buttons=self.main_buttons(target))
                self.push_buttons_silent(exclude=target)
                self.admin_pending(
                    chat_id, "وُوفق على %s ✓" % request.get("name", "مشرف"))
                return True
            if text == "رفض":
                pending.remove(request)
                self.settings["pending_supervisors"] = pending
                self.save_settings()
                self._admin_log("رفض المدير مشرف %s"
                                % request.get("name", "مشرف"))
                self.send(target, "رفض المدير طلب ربطك مشرفاً.")
                self.admin_pending(
                    chat_id, "رُفض %s." % request.get("name", "مشرف"))
                return True
            self.admin_pending_detail(chat_id, target)
            return True
        return False

    def _absent_pick_prompt(self, chat_id, state, idx, number, day):
        emp = self.data.employees[idx]
        options = self.data.absent_options(idx, day)
        labels = {}
        rows = []
        for option in options:
            label = "غياب " + option["text"]
            labels[label] = option["which"]
            rows.append([(label, "absent_shift")])
        rows.append([("تراجع", "absent_back")])
        self.states[chat_id] = dict(
            state, step="absent_pick", idx=idx, number=number,
            day=int(day), labels=labels, options=options)
        self.send(chat_id,
                  "غياب رقم %d — %s — يوم %d:\nغياب الشفت "
                  "الصباحي أم المسائي؟ اختر الشفت بوقته، "
                  "فيُسجل غياب ذلك الشفت وحده لا اليوم كاملاً:"
                  % (number, emp["name"], int(day)),
                  buttons=rows)

    def status_buttons(self, edit=False, emp=None, day=None):
        # «إجازة» من لوحة التحكم فقط بتاريخيها ونوعها، فلا زر لها
        # في البوت حتى لا تُسجل يوماً واحداً بلا تاريخين.
        statuses = [st for st in STATUSES if st != "إجازة"]
        rows = []
        for i in range(0, len(statuses), 2):
            rows.append([(statuses[j], "status:%d" % j)
                         for j in range(i, min(i + 2, len(statuses)))])
        rows.append([("🕐 نسيت تحضيره", "forgot")])
        if edit:
            rows.append([("دوام اليوم", "today_schedule")])
            rows.append([("⚠️ مخالفة", "violation"),
                         ("📄 إنذار", "warning")])
            rows.append([("💸 خصم بمبلغ", "deduction")])
            if emp is not None and violations_of(emp):
                rows.append([("إلغاء مخالفة/خصم مسجل",
                              "violation_cancel")])
            rows.append([("🗑 إلغاء التحضير", "cancel_attendance")])
        rows.append([("🏠 القائمة الرئيسية", "home")])
        return rows

    NIGHT_QUICK = {"4 فجراً": "04:00", "5 فجراً": "05:00",
                   "6 فجراً": "06:00"}

    def night_buttons(self):
        return [[("4 فجراً", "night4"), ("5 فجراً", "night5"),
                 ("6 فجراً", "night6")],
                [("وقت آخر", "night_other")],
                [("🏠 القائمة الرئيسية", "home")]]

    # ---- «دوام اليوم» من البوت: زر واحد يجمع الاستثناءات ----
    def _manual_start_prompt(self, number, name):
        return ("وقت يدوي لدوام اليوم %d — %s\n"
                "اكتب بداية الدوام بالساعة والدقائق: 24 ساعة مثل "
                "14:00، أو 12 ساعة مع الكلمة مثل 2 ظهراً.\n"
                "12 صباحاً تعني 12:00 بعد منتصف الليل بداية اليوم."
                % (number, name))

    def _manual_end_prompt(self, number, name, start):
        return ("وقت يدوي لدوام اليوم %d — %s\n"
                "البداية %s. اكتب نهاية الدوام بالساعة والدقائق: "
                "24 ساعة مثل 22:00، أو 12 ساعة مع الكلمة مثل "
                "10 ليلاً. و12 ليلاً تعني نهاية اليوم 24:00."
                % (number, name, arabic_clock(start)))

    def _today_buttons(self, emp, day):
        rows = [[("شفت واحد اليوم", "today_one"),
                 ("شفتان اليوم", "today_two")],
                [("🌙 عمل ليلاً", "today_night"),
                 ("وقت يدوي", "today_manual")]]
        if today_exception_of(emp, day):
            rows.append([("إلغاء دوام اليوم", "today_cancel")])
        return rows

    def _start_today(self, chat_id, idx, number, day):
        emp = self.data.employees[idx]
        self.states[chat_id] = {
            "step": "today_pick", "idx": idx, "number": number,
            "name": emp.get("name", ""), "day": int(day)}
        current = today_exception_text(emp, day)
        self.send(
            chat_id,
            "دوام اليوم %d — %s — يوم %d\nشفته الأصلي: %s%s\n"
            "اختر دوامه لليوم فقط، وشفته الأصلي لا يتغير لباقي "
            "الأيام:"
            % (number, emp.get("name", ""), int(day),
               self.data.shift_label(idx),
               "\nالحالي: " + current if current else ""),
            buttons=self._today_buttons(emp, day))

    def _today_result_text(self, idx, day, headline):
        emp = self.data.employees[idx]
        punches = emp.get("punches", {}).get(str(day), {})
        status = emp.get("days", {}).get(str(day), "")
        late = (punches.get("late1_min", 0) or 0) + \
            (punches.get("late2_min", 0) or 0)
        lines = [headline]
        entered = punches.get("in1") or punches.get("in2")
        if entered:
            lines.append(
                "دخوله %s باقٍ، حالته %s، %s."
                % (arabic_clock(entered), status or "—",
                   "التأخير %d دقيقة" % late if late
                   else "بلا تأخير"))
        elif status:
            lines.append("حالته %s، ولم يُسجل دخوله بعد." % status)
        else:
            lines.append(
                "⚠️ ضُبط دوامه فقط، لم يُسجل دخوله بعد. إن كان "
                "حاضراً الآن اضغط «🟢 حضّر دخوله الآن» فيُسجل "
                "دخوله بوقت الرسالة، وإلا سيصلك إشعار «لم يحضر» "
                "بعد بداية دوامه المختار + 15 دقيقة.")
        return "\n".join(lines)

    def _entered(self, idx, day):
        punches = self.data.employees[idx].get(
            "punches", {}).get(str(day), {})
        return bool(punches.get("in1") or punches.get("in2"))

    def _schedule_reply(self, chat_id, idx, number, name, day, headline):
        """رد ضبط الدوام: زر فوري لتحضير الدخول إن لم يدخل بعد،
        فلا يظن المشرف أن «سُجّل» تعني دخولاً."""
        text = self._today_result_text(idx, day, headline)
        if self._entered(idx, day):
            self.send(chat_id, text, buttons=self.main_buttons(chat_id))
        else:
            self.states[chat_id] = {
                "step": "enter_now", "idx": idx, "number": number,
                "name": name, "day": int(day),
                "date": self._today().isoformat()}
            self.send(chat_id, text, buttons=[
                [("🟢 حضّر دخوله الآن", "enter_now")],
                [("🏠 القائمة الرئيسية", "home")]])

    def _mark_absent_handled(self, state, action_text):
        if not state or not state.get("absent_key"):
            return
        alerts = self.data.absent_alerts()
        entry = alerts.get(state["absent_key"]) or {}
        worker = (entry.get("workers") or {}).setdefault(
            str(state["number"]), {"name": state.get("name", "")})
        # ضبط الدوام وحده لا يعالج إشعار لم يحضر: يبقى بلا
        # معالجة حتى يدخل فعلاً أو يُحضّر غائباً
        idx = state.get("idx")
        if idx is not None and self._entered(idx, state.get("day", 0)):
            worker["handled_by"] = state.get("handled_by", "")
            worker["action"] = action_text
        else:
            worker.pop("handled_by", None)
            worker.pop("action", None)
        alerts[state["absent_key"]] = entry
        self.data.save_absent_alerts(alerts)

    def _refresh_today_alerts(self, day):
        today = self._today()
        if int(day) == today.day:
            for key in list(self._absent_local()):
                if key.startswith(today.isoformat() + "|"):
                    self.refresh_absent_alert(key, today)
            self.check_absent_alerts(self._now())

    def _apply_day_schedule(self, chat_id, state, sched_type,
                            start=None, end=None):
        supervisor = self.sup_name(chat_id)
        try:
            record = self.data.set_day_schedule(
                state["idx"], state["day"], sched_type, by=supervisor,
                source="البوت — %s" % supervisor,
                start_text=start, end_text=end)
        except SaveError:
            self.states.pop(chat_id, None)
            self.send(chat_id,
                      "⚠️ لم يُحفظ ضبط الدوام، أعد الإرسال. "
                      "لم يُسجل شيء.",
                      buttons=self.main_buttons(chat_id))
            return None
        self.states.pop(chat_id, None)
        if record is None:
            self.send(chat_id,
                      "⚠️ الوقت غير صحيح، لم يُسجل شيء.",
                      buttons=self.main_buttons(chat_id))
            return None
        if not self.data.verify_exception_on_disk(
                state["idx"], state["day"], date=self._today()):
            self.send(chat_id,
                      "⚠️ لم يُحفظ ضبط الدوام، أعد الإرسال.",
                      buttons=self.main_buttons(chat_id))
            return None
        state = dict(state, handled_by=supervisor)
        self._mark_absent_handled(state, day_schedule_text(record))
        self.on_change()
        self._schedule_reply(
            chat_id, state["idx"], state["number"], state["name"],
            state["day"],
            "ضُبط دوام %d — %s — يوم %d (%d/%d): %s"
            % (state["number"], state["name"], state["day"],
               self._today().month, self._today().year,
               day_schedule_text(record)))
        self._refresh_today_alerts(state["day"])
        return record

    def _apply_cancel_today(self, chat_id, state):
        supervisor = self.sup_name(chat_id)
        cancelled = self.data.cancel_today_schedule(
            state["idx"], state["day"],
            source="البوت — %s" % supervisor)
        self.states.pop(chat_id, None)
        if not cancelled:
            self.send(chat_id,
                      "لا يوجد دوام يوم استثنائي لهذا العامل، "
                      "ولم يتغير شيء.",
                      buttons=self.main_buttons(chat_id))
            return ""
        state = dict(state, handled_by=supervisor)
        self._mark_absent_handled(
            state, "إلغاء دوام اليوم والرجوع للشفت الأصلي")
        self.on_change()
        self._schedule_reply(
            chat_id, state["idx"], state["number"], state["name"],
            state["day"],
            "أُلغي دوام اليوم لرقم %d — %s — يوم %d، ورجع "
            "لشفته الأصلي"
            % (state["number"], state["name"], state["day"]))
        self._refresh_today_alerts(state["day"])
        return cancelled

    def _apply_night(self, chat_id, idx, number, name, day, end):
        """تطبيق الاستثناء الليلي من البوت: الرد يوضح أن الدوام
        ضُبط فقط ولم يُسجل الدخول، مع زر فوري لتحضيره إن حاضر."""
        supervisor = self.sup_name(chat_id)
        try:
            exc = self.data.set_night_exception(
                idx, day, end, by=supervisor,
                source="البوت — %s" % supervisor)
        except SaveError:
            self.states.pop(chat_id, None)
            self.send(chat_id,
                      "⚠️ لم يُحفظ العمل الليلي، أعد الإرسال. "
                      "لم يُسجل شيء.",
                      buttons=self.main_buttons(chat_id))
            return None
        self.states.pop(chat_id, None)
        if exc is None or not self.data.verify_exception_on_disk(
                idx, day, date=self._today()):
            self.send(chat_id,
                      "⚠️ لم يُحفظ العمل الليلي، أعد الإرسال.",
                      buttons=self.main_buttons(chat_id))
            return None
        self.on_change()
        self._schedule_reply(
            chat_id, idx, number, name, day,
            "🌙 ضُبط دوام %d — %s — يوم %d (%d/%d): %s"
            % (number, name, day, self._today().month,
               self._today().year, night_exception_text(exc)))
        self._refresh_today_alerts(day)
        return exc

    # ---- «نسيت تحضيره» من البوت ----
    FORGOT_REASONS = ("نسيان المشرف", "انشغال", "سبب آخر")

    def _start_forgot(self, chat_id, idx, number, day):
        emp = self.data.employees[idx]
        self.states[chat_id] = {
            "step": "forgot_kind", "idx": idx, "number": number,
            "name": emp.get("name", ""), "day": int(day)}
        self.send(chat_id,
                  "🕐 نسيت تحضيره: رقم %d — %s — يوم %d\n"
                  "المنسي دخول أم خروج؟"
                  % (number, emp.get("name", ""), int(day)),
                  buttons=[[("🟢 دخول", "forgot_in"),
                            ("🔴 خروج", "forgot_out")],
                           [("✖ إلغاء", "cancel")]])

    def _forgot_refresh_alerts(self, day):
        """يختفي من إشعارات لم يحضر/لم يخرج عند الكل: تحديث
        رسائل الإشعار المفتوحة لليوم نفسه بآليتها الحالية."""
        today = self._today()
        if int(day) == today.day:
            for key in list(self._absent_local()):
                if key.startswith(today.isoformat() + "|"):
                    self.refresh_absent_alert(key, today)

    def _apply_forgot(self, chat_id, state, reason, time_text):
        supervisor = self.sup_name(chat_id)
        result = self.data.correct_punch(
            state["idx"], state["kind"], state["day"],
            state["actual"], by=supervisor, reason=reason,
            corrected_at=time_text,
            source="البوت — %s" % supervisor, today=self._today())
        self.states.pop(chat_id, None)
        if not result.get("ok"):
            self.send(chat_id,
                      "⚠️ %s" % result.get("error", "لم يُسجل شيء."),
                      buttons=self.main_buttons(chat_id))
            return result
        self.on_change()
        self._forgot_refresh_alerts(result["day"])
        if result["day"] != state["day"]:
            self._forgot_refresh_alerts(state["day"])
        self.send(chat_id,
                  "✓ %s\nيوم %d: %s — %s ✓"
                  % (result["text"], result["day"], result["label"],
                     result["status"] or "—"),
                  buttons=self.main_buttons(chat_id))
        return result

    # الشكل 1 المعتمد: نقطة ملونة بجانب رقم اليوم حسب حالة العامل
    DAY_DOTS = {"حاضر": "🟢", "غائب": "🔴", "نصف دوام": "🟡",
                "تأخير": "🟡", "إجازة": "🔵", "إجازة أسبوعية": "🔵",
                "سكليف": "🔵", "": "⚪"}

    def day_buttons(self, emp=None):
        days = period_days(self.data.year, self.data.month)
        if emp is None:  # اختيار يوم بلا عامل محدد: كما كان
            rows = [[("📅 اليوم", "day:today")]]
            for i in range(0, len(days), 6):
                rows.append([(str(d), "day:%d" % d)
                             for d in days[i:i + 6]])
        else:
            statuses = emp.get("days", {}) or {}
            def dot(d):
                return self.DAY_DOTS.get(
                    statuses.get(str(d), "") or "", "⚪")
            rows = [[("%s اليوم" % dot(self._today().day),
                      "day:today")]]
            for i in range(0, len(days), 6):
                rows.append([("%s %d" % (dot(d), d), "day:%d" % d)
                             for d in days[i:i + 6]])
        rows.append([("🏠 القائمة الرئيسية", "home")])
        return rows

    # ---- صفحة حضور موظفين 2 داخل تلقرام ----
    # الخدمة تتحقق من توقيع initData وصلاحية المشرف وتستقبل
    # العملية، والتسجيل هنا بمنطق الكشف الحالي نفسه وحفظه
    # المتحقق بقراءة القرص: لا «تم» في الصفحة قبل تأكيدنا.
    def webapp_config(self):
        token = self.settings.get("token", "") or ""
        bot_id = token.split(":", 1)[0]
        return {
            "bot_id": int(bot_id) if bot_id.isdigit() else 0,
            "manager_id": self.settings.get("manager_id") or "",
            "manager_name": self.sup_name(
                self.settings.get("manager_id")) if self.settings.get(
                "manager_id") else "المدير",
            "supervisors": [{
                "id": chat_id,
                "name": self.sup_name(chat_id),
                "webapp": bool(self.has_webapp(chat_id)),
            } for chat_id in self.settings.get("supervisors", [])],
        }

    @staticmethod
    def _webapp_amount(value):
        try:
            amount = float(value or 0)
        except (TypeError, ValueError):
            return 0
        return int(amount) if amount == int(amount) else amount

    @staticmethod
    def _webapp_note_items(raw):
        """ملاحظات سليمة فقط بصيغة العقد الثابت {text,by,at}."""
        items = []
        if isinstance(raw, list):
            for item in raw:
                if not isinstance(item, dict):
                    continue
                text = str(item.get("text") or "").strip()
                if not text:
                    continue
                items.append({
                    "text": text,
                    "by": str(item.get("by") or ""),
                    "at": str(item.get("at") or ""),
                })
        return items

    def _webapp_day_notes(self, date_iso):
        store = self.settings.get("webapp_day_notes")
        if not isinstance(store, dict):
            return []
        return self._webapp_note_items(store.get(str(date_iso)))

    def _webapp_worker_detail(self, emp):
        """تفاصيل العامل لصفحة الحضور بعقد ثابت: شهر الفترة
        كاملاً {day,code,label}، إجازاته نصوصاً، مخالفاته
        {kind,note,amount,date}، وملاحظاته {text,by,at}."""
        codes = {"حاضر": "present", "غائب": "absent",
                 "نصف دوام": "half", "تأخير": "late",
                 "سكليف": "sick", "إجازة": "leave",
                 "إجازة أسبوعية": "weekly_leave"}
        month = []
        for d in period_days(self.data.year, self.data.month):
            status = emp.get("days", {}).get(str(d), "") or ""
            leave = leave_of(emp, d)
            absences = shift_absences_of(emp, d)
            if leave:
                code = "leave"
                label = "إجازة %s" % (leave.get("type") or "أخرى")
            elif status == "إجازة أسبوعية":
                code, label = "weekly_leave", status
            elif len(absences) == 2:
                code, label = "absent", "غياب الشفتين"
            elif "morning" in absences:
                code, label = "absent_morning", "غياب الشفت الصباحي"
            elif "evening" in absences:
                code, label = "absent_evening", "غياب الشفت المسائي"
            elif status in codes:
                code, label = codes[status], status
            elif status:
                code, label = "other", status
            else:
                code, label = "empty", "لم يُسجل"
            punches = emp.get("punches", {}).get(str(d), {})
            edited = {}
            for slot in ("in1", "out1", "in2", "out2"):
                item = punch_edited_of(emp, d, slot)
                if item:
                    edited[slot] = {
                        "by": item.get("by", ""),
                        "reason": item.get("reason", "")}
            month.append({
                "day": d, "code": code, "label": label,
                "status": status,
                "punches": {slot: punches.get(slot, "")
                            for slot in ("in1", "out1", "in2",
                                         "out2")},
                "edited": edited,
                "absences": sorted(absences.keys())
                if isinstance(absences, dict) else []})
        violations = []
        for item in violations_of(emp):
            date = str(item.get("date") or "")
            if not date and item.get("day"):
                try:
                    date = period_date(
                        self.data.year, self.data.month,
                        int(item["day"])).isoformat()
                except (TypeError, ValueError):
                    date = ""
            violations.append({
                "kind": item.get("kind"),
                "note": str(item.get("note") or "").strip(),
                "amount": (self._webapp_amount(item.get("amount"))
                           if item.get("kind") == "deduction" else 0),
                "date": date,
            })
        return {
            "month": month,
            "leaves": [leave_text(record)
                       for record in leave_records(emp)],
            "violations": violations,
            "notes": self._webapp_note_items(emp.get("notes")),
        }

    def webapp_snapshot(self, now=None):
        """حالة اليوم لصفحة الحضور: كل عامل في صفحة واحدة
        دخول/خروج/انتهى، من بيانات اليوم الفعلية لا المعروضة.
        العقد الثابت فوقها: detail لكل عامل، وdashboard
        (دخول اليوم بالساعة، الخروج القادم، أعداد داخل/انتهى/
        غائب/إجازة)، وcenter (إجازات ومخالفات الفترة ومجموع
        الخصم)، وsummary_text للمشاركة، وday_notes لليوم.
        «انتهى» في dashboard من أنهى دوامه فعلاً، فلا يشمل
        الغائب ولا المجاز لأنهما عددان مستقلان بجانبه."""
        now = now or self._now()
        today = now.date()
        self.data.apply_pending_shifts(now=now)
        with self.data.period_context(today):
            day = today.day
            self.refresh_off_shift_alerts()
            workers = []
            hourly_counts = [0] * 24
            inside_count = done_count = 0
            absent_count = leave_count = 0
            exit_ends = []
            center_leaves = []
            center_violations = []
            deduction_total = 0
            for idx, emp in enumerate(self.data.employees):
                name = emp.get("name", "").strip()
                if not name:
                    continue
                shift = self.data.shift_of(idx) or 0
                periods = self.data.effective_periods(emp, day)
                status = emp.get("days", {}).get(str(day), "")
                punches = emp.get("punches", {}).get(str(day), {})
                absences = shift_absences_of(emp, day)
                events = Data._punch_events(punches)
                inside = bool(events and events[-1][0] == "in")
                entered = any(k == "in" for k, _t, _m in events)
                late = bool(punches.get("late1") or punches.get("late2"))
                period = 1
                if len(periods) == 2 and (
                        punches.get("in2") or punches.get("out1")
                        or "morning" in absences):
                    period = 2
                # داخل من أمس بعد منتصف الليل: صفحة الخروج ليوم أمس
                yesterday_inside = False
                if not inside and now.hour < 6:
                    days = period_days(self.data.year, self.data.month)
                    if day in days and days.index(day) > 0:
                        prev = days[days.index(day) - 1]
                        yesterday_inside = self._inside(emp, prev)
                if inside or yesterday_inside:
                    page = "exit"
                elif status in ("حاضر", "سكليف", "إجازة",
                                "إجازة أسبوعية") or leave_of(emp, day):
                    page = "done"
                elif status == "غائب" and not (
                        "morning" in absences
                        and "evening" not in absences
                        and not entered):
                    page = "done"
                elif entered and not self.data._punch_available(
                        emp, day, "in"):
                    page = "done"
                else:
                    page = "entry"
                absent = bool(status == "غائب" and page == "done")
                leave_today = bool(
                    leave_of(emp, day)
                    or status in ("إجازة", "إجازة أسبوعية"))
                if page == "done":
                    if absent:
                        status_text = shift_absence_text(emp, day) \
                            or "غائب اليوم"
                        chip = "غائب"
                    elif status:
                        status_text = status
                        chip = status
                    else:
                        status_text = "خرج"
                        chip = "خرج"
                elif page == "entry" and "morning" in absences:
                    status_text = "غائب الشفت الصباحي"
                    chip = ""
                elif page == "entry" and today_exception_of(emp, day):
                    status_text = today_exception_text(emp, day)
                    chip = ""
                else:
                    status_text = ""
                    chip = ""
                in_at = punches.get("in2") or punches.get("in1") or ""
                out_at = punches.get("out2") or punches.get("out1") or ""
                if yesterday_inside:
                    days = period_days(self.data.year, self.data.month)
                    prev = days[days.index(day) - 1]
                    prev_p = emp.get("punches", {}).get(str(prev), {})
                    in_at = prev_p.get("in2") or prev_p.get("in1") or ""
                # dashboard: دخول اليوم بالساعة وأعداد اليوم
                for slot in ("in1", "in2"):
                    parsed = parse_clock_time(punches.get(slot)) \
                        if punches.get(slot) else None
                    if parsed:
                        hourly_counts[int(parsed[:2])] += 1
                if page == "exit":
                    inside_count += 1
                    if yesterday_inside:
                        days = period_days(
                            self.data.year, self.data.month)
                        prev = days[days.index(day) - 1]
                        prev_periods = self.data.effective_periods(
                            emp, prev)
                        prev_p = emp.get("punches", {}).get(
                            str(prev), {})
                        pidx = 1 if len(prev_periods) > 1 and \
                            prev_p.get("in2") else 0
                        exit_ends.append((
                            prev_periods[min(
                                pidx, len(prev_periods) - 1)][1],
                            self.data.shift_name(shift)))
                    else:
                        pidx = 1 if len(periods) > 1 and (
                            punches.get("in2") or period == 2) else 0
                        exit_ends.append((
                            periods[min(pidx, len(periods) - 1)][1],
                            self.data.shift_name(shift)))
                if page == "done" and not absent and not leave_today:
                    done_count += 1
                if absent:
                    absent_count += 1
                if leave_today:
                    leave_count += 1
                detail = self._webapp_worker_detail(emp)
                for record in leave_records(emp):
                    center_leaves.append({
                        "id": emp_number(idx), "name": name,
                        "text": leave_text(record)})
                for item in detail["violations"]:
                    center_violations.append({
                        "id": emp_number(idx), "name": name,
                        "kind": item["kind"], "note": item["note"],
                        "amount": item["amount"]})
                    if item["kind"] == "deduction":
                        deduction_total += item["amount"]
                workers.append({
                    "id": emp_number(idx), "name": name,
                    "shift": shift, "page": page, "period": period,
                    "entered": bool(entered or yesterday_inside),
                    "in_at": in_at, "out_at": out_at, "late": late,
                    "absent": absent,
                    "absent_scope": ("morning" if "morning" in absences
                                     and "evening" not in absences
                                     else ""),
                    "status_text": status_text, "chip_text": chip,
                    "day_label": "دوام أمس" if yesterday_inside else "",
                    "last_op": (self._webapp_last_op(emp, day) or {})
                    .get("label", ""),
                    "periods": [list(p) for p in periods],
                    "shift_name": self.data.shift_name(shift),
                    "shift_periods": [
                        list(p) for p in
                        self.data.shift_periods_of(shift)]
                    if shift else [],
                    "shift_label": self.data.periods_label(emp, day),
                    "off_shift": [
                        dict(e, by_color=supervisor_color(e["by"])
                             or "")
                        for e in self.data.off_shift_entries(idx, day)],
                    "early_exit": bool(
                        page == "exit" and not yesterday_inside
                        and self.data.early_exit(
                            idx, day, now.strftime("%H:%M"))),
                    "detail": detail,
                })
            weekday = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس",
                       "الجمعة", "السبت", "الأحد"][today.weekday()]
            # الخروجات القادمة منظمة بأوقات الشفتات (3.22): من
            # خروجهم بنفس الوقت يُجمعون سطراً واحداً بعددهم
            # مجمّعاً وأسماء شفتاتهم، مرتبين زمنياً.
            exits_by_end = {}
            for end, shift_name in exit_ends:
                group = exits_by_end.setdefault(
                    end, {"end": end, "count": 0, "shifts": []})
                group["count"] += 1
                if shift_name and shift_name not in group["shifts"]:
                    group["shifts"].append(shift_name)
            exits = [dict(group, at="%02d:%02d" % (
                        group["end"] // 60, group["end"] % 60),
                     label=shift_clock(group["end"]))
                     for _end, group in sorted(exits_by_end.items())]
            next_exit = None
            if exits:
                first = exits[0]
                next_exit = {
                    "label": "الخروج الأقرب " + first["label"],
                    "at": first["at"],
                    "count": first["count"],
                    "shifts": first["shifts"],
                }
            return {
                "date": today.isoformat(),
                "date_label": "%s، %d/%d/%d — كشف تحضير الأجانب"
                              % (weekday, today.day, today.month,
                                 today.year),
                "workers": workers,
                "shifts": [
                    {"id": d["id"], "name": d["name"],
                     "periods": d["periods"],
                     "label": self.data.shift_def_text(d["id"]),
                     "builtin": d["builtin"], "by": d["by"],
                     "count": sum(1 for w in workers
                                  if w["shift"] == d["id"])}
                    for d in self.data.shift_defs()],
                "summary": {
                    "present": sum(1 for w in workers if w["entered"]),
                    "late": sum(1 for w in workers if w["late"]),
                    "missing": sum(1 for w in workers
                                   if not w["entered"]),
                },
                "dashboard": {
                    "shifts": [
                        {"id": d["id"], "name": d["name"],
                         "periods": d["periods"],
                         "label": self.data.shift_def_text(d["id"]),
                         "builtin": d["builtin"], "by": d["by"],
                         "count": sum(1 for w in workers
                                      if w["shift"] == d["id"])}
                        for d in self.data.shift_defs()],
                    "period_days": period_days(
                        self.data.year, self.data.month),
                    "today_day": day,
                    "period_label": "%d/%d" % (
                        self.data.month, self.data.year),
                    "hourly": [{"hour": hour, "count": count}
                               for hour, count in
                               enumerate(hourly_counts) if count],
                    "next_exit": next_exit,
                    "exits": exits,
                    "inside": inside_count,
                    "done": done_count,
                    "absent": absent_count,
                    "leave": leave_count,
                },
                "center": {
                    "leaves": center_leaves,
                    "violations": center_violations,
                    "deduction_total": self._webapp_amount(
                        deduction_total),
                },
                "summary_text": self.summary_text(
                    today=today, now=now),
                "day_notes": self._webapp_day_notes(
                    today.isoformat()),
            }

    def _webapp_done_store(self):
        store = self.settings.get("webapp_done")
        if not isinstance(store, dict):
            store = {}
            self.settings["webapp_done"] = store
        return store

    def apply_webapp_op(self, op, now=None):
        """تنفيذ عملية صفحة الحضور في الخيط الرئيسي بمنطق الكشف
        نفسه. يرجع {request_id, ok, message, undoable} ولا «تم»
        إلا بعد حفظ متحقق بقراءة القرص."""
        now = now or datetime.datetime.now()
        # مغلف توافق OP1: خدمة الصفحة الحية لا تقبل بعدُ أسماء
        # الإجراءات الجديدة (3.18) ولا حقولها، فتصل داخل ملاحظة
        # منظمة وتُفك هنا؛ وإن حُدّثت الخدمة وصلت بأسمائها
        # الأصلية وعملت بالطريق نفسه دون تغيير في الصفحة.
        if op.get("action") == "note" and str(
                op.get("note", "")).startswith("OP1:"):
            try:
                payload = json.loads(op["note"][4:])
            except (TypeError, ValueError):
                payload = None
            if isinstance(payload, dict) and payload.get("a"):
                merged = dict(op)
                merged.update(payload)
                merged["action"] = payload["a"]
                merged["note"] = ""
                op = merged
        request_id = str(op.get("request_id", ""))
        store = self._webapp_done_store()
        if request_id in store:
            saved = store[request_id]
            return {"request_id": request_id, "ok": bool(saved.get("ok")),
                    "message": saved.get("message", ""),
                    "undoable": bool(saved.get("undoable"))}
        if op.get("action") == "scan":
            # المسح قراءة فقط: لا حفظ ولا سجل ولا مخزن تكرار.
            result = self._apply_webapp_op_inner(op, now)
            return {"request_id": request_id,
                    "ok": bool(result.get("ok")),
                    "message": result.get("message", ""),
                    "undoable": False,
                    "worker_id": result.get("worker_id"),
                    "worker_name": result.get("worker_name", "")}
        result = self._apply_webapp_op_inner(op, now)
        record = dict(result)
        record.update({
            "action": op.get("action", ""),
            "worker_id": op.get("worker_id"),
            "supervisor_id": op.get("supervisor_id"),
            "absent_scope": op.get("absent_scope", ""),
            "worker_ids": op.get("worker_ids") or [],
            "bulk_action": op.get("bulk_action", ""),
            "undo_of": op.get("undo_of", ""),
            "offline": bool(op.get("offline")),
            "client_created_at_ms": op.get("client_created_at_ms"),
            "at_ms": int(now.timestamp() * 1000),
        })
        store[request_id] = record
        while len(store) > 500:
            store.pop(next(iter(store)), None)
        try:
            self.save_settings()
        except Exception:
            pass
        if result.get("ok"):
            # أي طريق سجّل دخولاً شاذاً اليوم (يوم معين/تعديل
            # أوقات) يُشعر المشرفين، والمفتاح يمنع التكرار؛
            # وأي تصحيح/إلغاء يغلق إشعاره عند الكل.
            try:
                with self.data.period_context(now.date()):
                    numbers = op.get("worker_ids") or [
                        op.get("worker_id")]
                    for raw in numbers:
                        try:
                            idx = int(raw or 0) - NUMBER_BASE
                        except (TypeError, ValueError):
                            continue
                        if 0 <= idx < len(self.data.employees):
                            for e in self.data.off_shift_entries(
                                    idx, now.day):
                                self.notify_off_shift(
                                    idx, now.day, e["time"],
                                    self.sup_name(
                                        op.get("supervisor_id")))
                    self.refresh_off_shift_alerts()
            except Exception:
                pass
            self.on_change()
        return {"request_id": request_id, "ok": bool(result.get("ok")),
                "message": result.get("message", ""),
                "undoable": bool(result.get("undoable"))}

    def _apply_webapp_op_inner(self, op, now):
        chat_id = op.get("supervisor_id")
        if not (chat_id in self.settings.get("supervisors", [])
                or self.is_manager(chat_id)) \
                or not self.has_webapp(chat_id):
            return {"ok": False,
                    "message": "هذه الصفحة للمشرفين المصرح لهم فقط."}
        # دون اتصال: عمر العملية حتى 12 ساعة ووقت التسجيل هو
        # وقت إنشائها الأصلي على جهاز المشرف، لا وقت وصولها.
        # وبغير offline يبقى الحد 10 دقائق كما كان.
        offline = op.get("offline") is True or op.get("offline") == 1 \
            or str(op.get("offline") or "").strip().lower() in (
                "true", "1", "yes")
        raw_created = (op.get("client_created_at_ms")
                       or op.get("created_at_ms")) if offline else \
            (op.get("created_at_ms")
             or op.get("client_created_at_ms"))
        try:
            created_ms = int(raw_created or 0)
        except (TypeError, ValueError):
            created_ms = 0
        limit_ms = (12 * 60 * 60 * 1000 if offline
                    else 10 * 60 * 1000)
        if created_ms and now.timestamp() * 1000 - created_ms \
                > limit_ms:
            return {"ok": False,
                    "message": "انتهت هذه العملية قبل وصولها للبرنامج "
                               "(%s)، فلم يُسجل شيء. أعدها من الصفحة."
                               % ("أقدم من 12 ساعة دون اتصال"
                                  if offline else "أقدم من 10 دقائق")}
        op_dt = (datetime.datetime.fromtimestamp(created_ms / 1000)
                 if created_ms else now)
        try:
            number = int(op.get("worker_id") or 0)
        except (TypeError, ValueError):
            number = 0
        idx = number - NUMBER_BASE
        supervisor = self.sup_name(chat_id)
        source = "البوت — %s" % supervisor
        action = op.get("action", "")
        if action == "scan":
            return self._webapp_scan(op)
        with self.data.period_context(op_dt.date()):
            try:
                if action == "note":
                    return self._webapp_note(
                        number, op, supervisor, source, op_dt)
                if action == "bulk":
                    return self._webapp_bulk(
                        op, supervisor, source, op_dt, now)
                if action == "add_worker":
                    return self._webapp_add_worker(
                        op, supervisor, source)
                if action == "manage_shift":
                    return self._webapp_manage_shift(
                        op, supervisor, source)
                if action == "undo":
                    original = self._webapp_done_store().get(
                        str(op.get("undo_of", "")))
                    if original and original.get("action") == "note":
                        return self._webapp_undo_note(
                            number, op, source, op_dt)
                    if original and original.get("action") == "bulk":
                        return self._webapp_undo_bulk(
                            op, source, op_dt, now)
            except SaveError:
                return {"ok": False,
                        "message": "لم تُحفظ الملاحظة على القرص، "
                                   "فلم يُسجل شيء. أعد المحاولة."}
            if not (0 <= idx < len(self.data.employees)) or not \
                    self.data.employees[idx].get("name", "").strip():
                return {"ok": False,
                        "message": "رقم العامل %d غير موجود في الكشف."
                                   % number}
            emp = self.data.employees[idx]
            name = emp["name"]
            day = op_dt.day
            time_text = op_dt.strftime("%H:%M")
            try:
                if action in ("entry", "exit"):
                    if action == "entry" and \
                            self.data.shift_of(idx) is None and \
                            self.data.valid_shift(
                                op.get("set_shift"),
                                allow_archived=False):
                        self.data.set_shifts(
                            idx, int(op["set_shift"]), by=supervisor)
                        self.data.log(
                            "اعتماد شفت رقم %d — %s: %s من صفحة الحضور"
                            % (number, name,
                               self.data.shift_name(
                                   op["set_shift"])), source=source)
                    kind = "in" if action == "entry" else "out"
                    if kind == "in" and not op.get(
                            "off_shift_confirmed"):
                        info = self.data.off_shift_info(
                            idx, day, time_text)
                        if info:
                            return {"ok": False,
                                    "needs_confirm": True,
                                    "message":
                                    "⚠️ انتبه، هذا تحضير في غير "
                                    "دوامه: %s (%d) دوامه %s، "
                                    "والآن %s. لم يُسجل شيء؛ "
                                    "أكّد من الصفحة إن كنت "
                                    "تقصده هو."
                                    % (name, number,
                                       info["shift_label"],
                                       arabic_clock(time_text))}
                    res = self.data.punch_verified(
                        idx, kind, day, time_text, source=source,
                        date=op_dt.date())
                    if not res.get("ok"):
                        return {"ok": False,
                                "message": "لم يُسجل %s %s (%d): %s"
                                           % ("دخول" if kind == "in"
                                              else "خروج",
                                              name, number,
                                              res.get("reason", ""))}
                    if action == "exit" and op.get("reason") and \
                            self.data.early_exit(
                                idx, res.get("day", day), time_text):
                        self.data.save_exit_reason(
                            idx, res.get("day", day),
                            str(op["reason"])[:200], supervisor)
                    if action == "entry":
                        self.notify_off_shift(
                            idx, res.get("day", day), time_text,
                            supervisor)
                    verb = "دخول" if action == "entry" else "خروج"
                    return {"ok": True, "undoable": True,
                            "day": res.get("day", day),
                            "time_text": time_text,
                            "message": "تم تسجيل %s %s (%d) الساعة %s."
                                       % (verb, name, number,
                                          arabic_clock(time_text))}
                if action == "day_attend":
                    return self._webapp_day_attend(
                        idx, number, name, op, supervisor, source,
                        op_dt, now)
                if action == "edit_attendance":
                    return self._webapp_edit_attendance(
                        idx, number, name, op, supervisor, source,
                        chat_id, now)
                if action == "today_schedule":
                    return self._webapp_today_schedule(
                        idx, number, name, op, supervisor, source)
                if action == "change_shift":
                    return self._webapp_change_shift(
                        idx, number, name, op, supervisor, source)
                if action == "cancel_last":
                    return self._webapp_cancel_last(
                        idx, number, name, day, op, source, op_dt)
                if action == "absent":
                    return self._webapp_absent(
                        idx, number, name, day, op, source, op_dt)
                if action == "undo":
                    return self._webapp_undo(
                        idx, number, name, op, source, op_dt)
            except SaveError:
                return {"ok": False,
                        "message": "لم يُحفظ التسجيل على القرص، "
                                   "فلم يُسجل شيء. أعد المحاولة."}
            return {"ok": False, "message": "إجراء غير معروف."}

    # ---- المميزات الخمس المنقولة من كيبورد البوت إلى الصفحة ----
    def _webapp_period_day(self, op):
        try:
            day = int(op.get("day") or 0)
        except (TypeError, ValueError):
            day = 0
        if day not in period_days(self.data.year, self.data.month):
            return 0
        return day

    def _webapp_manage_shift(self, op, supervisor, source):
        """إضافة/تعديل/أرشفة شفت مخصص من صفحة الحضور للمشرفين
        أصحاب صلاحيتها، بمنطق سجل الشفتات نفسه وحفظه المتحقق."""
        mode = op.get("mode")
        periods = op.get("periods") or []
        if mode == "add":
            shift_id, err = self.data.add_custom_shift(
                op.get("name"), periods, by=supervisor,
                source=source)
            if not shift_id:
                return {"ok": False, "message": err}
            return {"ok": True, "undoable": False,
                    "message": "أُضيف شفت جديد: %s ✓ وترتب لحاله "
                               "في الكشف والتفاصيل والصفحة والبوت."
                               % self.data.shift_def_text(shift_id)}
        if mode == "edit":
            ok, err = self.data.update_custom_shift(
                op.get("shift_id"), op.get("name"), periods,
                by=supervisor, source=source)
            if not ok:
                return {"ok": False, "message": err}
            return {"ok": True, "undoable": False,
                    "message": "حُفظ تعديل الشفت: %s ✓ وينعكس على "
                               "عماله من الآن."
                               % self.data.shift_def_text(
                                   op.get("shift_id"))}
        if mode == "archive":
            ok, err = self.data.archive_custom_shift(
                op.get("shift_id"), by=supervisor, source=source)
            if not ok:
                return {"ok": False, "message": err}
            return {"ok": True, "undoable": False,
                    "message": "أُرشف الشفت: %s ✓ وتاريخه باقٍ "
                               "باسمه."
                               % self.data.shift_def_text(
                                   op.get("shift_id"))}
        return {"ok": False, "message": "اختر إضافة أو تعديلاً أو أرشفة."}

    def _webapp_add_worker(self, op, supervisor, source):
        """إضافة عامل من الصفحة بمنطق البوت نفسه: اسم كامل، رفض
        المكرر، أول خانة فارغة 1001-1100، شفت، سجل، وانتشار
        للأمام. لا «تم» إلا بعد ظهوره في قراءة القرص."""
        name = str(op.get("name") or "").strip()
        shift = op.get("shift")
        if len(name) < 3 or name.isdigit():
            return {"ok": False,
                    "message": "أرسل اسم العامل كاملاً بالحروف."}
        if not self.data.valid_shift(shift, allow_archived=False):
            return {"ok": False, "message": "اختر شفت العامل."}
        if any(e.get("name", "").strip() == name
               for e in self.data.employees):
            return {"ok": False,
                    "message": "يوجد عامل بنفس الاسم في الكشف، "
                               "لم يُضف."}
        idx = self.data.first_empty()
        if idx is None:
            return {"ok": False,
                    "message": "الكشف ممتلئ، لا رقم فارغ."}
        self.data.clear_shift(idx)
        self.data.employees[idx] = {
            "name": name, "off": "", "section": "", "days": {},
            "times": {}, "punches": {}, "marked_by": {},
            "corrections": {}, "night_exceptions": {},
            "day_schedules": {}}
        self.data.save()
        self.data.propagate_worker_forward(name, idx)
        self.assign_shift(idx, int(shift), by=supervisor)
        label = self.data.shift_name(shift)
        self.data.log("إضافة عامل رقم %d — %s — %s"
                      % (emp_number(idx), name, label),
                      source=source)
        fresh, _fp = self.data._read_fresh()
        period = self.data._sheet2(fresh).get("periods", {}).get(
            period_key(self.data.year, self.data.month)) or {}
        emps = period.get("employees") or []
        if not (idx < len(emps)
                and emps[idx].get("name", "").strip() == name):
            return {"ok": False,
                    "message": "لم تُحفظ الإضافة على القرص، "
                               "فلم يُسجل شيء. أعد المحاولة."}
        return {"ok": True, "undoable": False,
                "message": "أُضيف: رقم %d — %s — %s ✓"
                           % (emp_number(idx), name, label)}

    def _webapp_change_shift(self, idx, number, name, op,
                             supervisor, source):
        """تغيير شفت عامل من الصفحة بسؤال «من اليوم أم من
        بكرة؟» كما في البوت؛ أول تعيين لعامل بلا شفت فوري."""
        shift = op.get("shift")
        if not self.data.valid_shift(shift, allow_archived=False):
            return {"ok": False, "message": "اختر الشفت الجديد."}
        label = self.data.shift_name(shift)
        current = self.data.shift_of(idx)
        if current is None:
            self.assign_shift(idx, int(shift), by=supervisor)
            self.data.log("تغيير شفت رقم %d — %s إلى %s"
                          % (number, name, label), source=source)
            return {"ok": True, "undoable": False,
                    "message": "حُفظ: رقم %d — %s صار %s ✓"
                               % (number, name, label)}
        when = op.get("when")
        if when not in ("today", "tomorrow"):
            return {"ok": False,
                    "message": "من اليوم أم من بكرة؟"}
        if when == "today":
            self.assign_shift(idx, int(shift), by=supervisor)
            self.data.log(
                "تغيير شفت رقم %d — %s إلى %s من اليوم"
                % (number, name, label), source=source)
            return {"ok": True, "undoable": False,
                    "message": "حُفظ: رقم %d — %s صار %s من اليوم ✓"
                               % (number, name, label)}
        eff = self._today() + datetime.timedelta(days=1)
        self.data.set_pending_shift(idx, int(shift), by=source,
                                    effective=eff)
        self.data.log(
            "تغيير شفت رقم %d — %s إلى %s يسري من بكرة %d/%d، "
            "واليوم على شفته القديم"
            % (number, name, label, eff.day, eff.month),
            source=source)
        return {"ok": True, "undoable": False,
                "message": "حُفظ: رقم %d — %s يصير %s من بكرة "
                           "%d/%d ✓ اليوم يبقى على شفته القديم: %s"
                           % (number, name, label, eff.day,
                              eff.month,
                              self.data.shift_label(idx))}

    def _webapp_today_schedule(self, idx, number, name, op,
                               supervisor, source):
        """دوام اليوم الاستثنائي من الصفحة بخيارات البوت نفسها:
        شفت واحد/شفتان اليوم/عمل ليلاً/وقت يدوي/إلغاء، بمنطق
        set_day_schedule وset_night_exception نفسهما."""
        day = self._today().day
        sched = op.get("sched")
        try:
            if sched in ("one", "two", "manual", "shift"):
                record = self.data.set_day_schedule(
                    idx, day, sched, by=supervisor, source=source,
                    start_text=op.get("start"),
                    end_text=op.get("end"),
                    shift_id=op.get("shift_id"))
                if record is None:
                    return {"ok": False,
                            "message": "الوقت غير صحيح، "
                                       "لم يُسجل شيء."}
                headline = ("ضُبط دوام %d — %s — يوم %d: %s"
                            % (number, name, day,
                               day_schedule_text(record)))
            elif sched == "night":
                exc = self.data.set_night_exception(
                    idx, day, op.get("night_end") or "",
                    by=supervisor, source=source)
                if exc is None:
                    return {"ok": False,
                            "message": "وقت انتهاء العمل الليلي "
                                       "غير صحيح، لم يُسجل شيء."}
                headline = ("ضُبط دوام %d — %s — يوم %d: %s"
                            % (number, name, day,
                               night_exception_text(exc)))
            elif sched == "cancel":
                cancelled = self.data.cancel_today_schedule(
                    idx, day, source=source)
                if not cancelled:
                    return {"ok": False,
                            "message": "لا يوجد دوام يوم استثنائي "
                                       "لهذا العامل، ولم يتغير شيء."}
                headline = ("أُلغي دوام اليوم لرقم %d — %s — "
                            "يوم %d، ورجع لشفته الأصلي"
                            % (number, name, day))
            else:
                return {"ok": False,
                        "message": "اختر نوع دوام اليوم."}
        except SaveError:
            return {"ok": False,
                    "message": "لم يُحفظ ضبط الدوام، أعد المحاولة. "
                               "لم يُسجل شيء."}
        if sched != "cancel" and not \
                self.data.verify_exception_on_disk(
                    idx, day, date=self._today()):
            return {"ok": False,
                    "message": "لم يُحفظ ضبط الدوام، أعد المحاولة."}
        self._refresh_today_alerts(day)
        return {"ok": True, "undoable": False,
                "message": self._today_result_text(
                    idx, day, headline)}

    def _webapp_day_attend(self, idx, number, name, op, supervisor,
                           source, op_dt, now):
        """تحضير يوم معين من الصفحة: يوم من الفترة ثم
        دخول/خروج بوقته الفعلي وسببه (correct_punch نفسه،
        فيظهر «(معدّل)» ومن عدّل وسببه) أو غياب بمنطق البوت."""
        day = self._webapp_period_day(op)
        if not day:
            return {"ok": False,
                    "message": "اختر يوماً من فترة الكشف الحالية."}
        kind = op.get("kind")
        reason = str(op.get("reason") or "").strip()
        emp = self.data.employees[idx]
        if kind in ("in", "out"):
            if not reason:
                return {"ok": False,
                        "message": "اكتب سبب التسجيل، فهو إلزامي."}
            result = self.data.correct_punch(
                idx, kind, day, str(op.get("time") or ""),
                by=supervisor, reason=reason,
                corrected_at=now.strftime("%H:%M"), source=source,
                today=self._today())
            if not result.get("ok"):
                return {"ok": False,
                        "message": result.get(
                            "error", "لم يُسجل شيء.")}
            self._forgot_refresh_alerts(result["day"])
            return {"ok": True, "undoable": False,
                    "message": "✓ %s — يوم %d: %s — %s ✓"
                               % (result["text"], result["day"],
                                  result["label"],
                                  result["status"] or "—")}
        if kind == "absent":
            scope = op.get("absent_scope") or "full"
            periods = self.data.effective_periods(emp, day)
            existing = emp.get("days", {}).get(str(day), "")
            try:
                if scope in ("morning", "evening") and \
                        len(periods) == 2:
                    result = self.data.edit_shift_absence(
                        idx, day, scope, source=source,
                        time_text=now.strftime("%H:%M"),
                        date=self._today())
                    return {"ok": True, "undoable": False,
                            "message": result["text"] + " ✓"}
                if existing:
                    return {"ok": False,
                            "message": "رقم %d — %s محضّر من قبل "
                                       "يوم %d: %s، ولن يتكرر. "
                                       "لتغييره استخدم «تعديل "
                                       "تحضير عامل» في الصفحة."
                                       % (number, name, day,
                                          existing)}
                self.data.set_status(
                    emp, day, "غائب", source=source,
                    number=number,
                    time_text=now.strftime("%H:%M"))
            except SaveError:
                return {"ok": False,
                        "message": "لم يُحفظ الغياب، أعد المحاولة. "
                                   "لم يُسجل شيء."}
            return {"ok": True, "undoable": False,
                    "message": "تم: رقم %d — %s — غائب — يوم %d ✓"
                               % (number, name, day)}
        return {"ok": False,
                "message": "اختر دخولاً أو خروجاً أو غياباً."}

    def _webapp_edit_attendance(self, idx, number, name, op,
                                supervisor, source, chat_id, now):
        """تعديل تحضير عامل كاملاً من الصفحة: أوقات
        الدخول/الخروج أو الحالة أو إلغاء بالشفت، بسبب إلزامي
        يظهر مع «(معدّل)» ومن عدّل كما في البرنامج."""
        day = self._webapp_period_day(op)
        if not day:
            return {"ok": False,
                    "message": "اختر يوماً من فترة الكشف الحالية."}
        reason = str(op.get("reason") or "").strip()
        if not reason:
            return {"ok": False,
                    "message": "اكتب سبب التعديل، فهو إلزامي."}
        emp = self.data.employees[idx]
        mode = op.get("mode")
        time_text = now.strftime("%H:%M")
        try:
            if mode == "times":
                return self._webapp_edit_times(
                    idx, number, name, day, op, supervisor,
                    source, reason, time_text)
            if mode == "status":
                status = op.get("status")
                if status not in [st for st in STATUSES
                                  if st != "إجازة"]:
                    return {"ok": False,
                            "message": "اختر الحالة الصحيحة. "
                                       "الإجازة من لوحة التحكم "
                                       "بتاريخيها ونوعها."}
                if status == "حاضر" and not self.has_bulk(chat_id):
                    return {"ok": False,
                            "message": "التحضير الكامل صلاحية "
                                       "تُمنح من المدير فقط، "
                                       "وليست ممنوحة لك."}
                scope = op.get("absent_scope") or "full"
                if status == "غائب" and scope in (
                        "morning", "evening") and len(
                        self.data.effective_periods(emp, day)) == 2:
                    result = self.data.edit_shift_absence(
                        idx, day, scope, source=source,
                        time_text=time_text, date=self._today())
                    self.data.log(
                        "تعديل تحضير رقم %d — %s — يوم %d: %s"
                        % (number, name, day, reason),
                        source=source)
                    return {"ok": True, "undoable": False,
                            "message": result["text"] + " ✓"}
                old = emp.get("days", {}).get(str(day), "") \
                    or "غير محضّر"
                self.data.set_status(
                    emp, day, status, source=source,
                    number=number, time_text=time_text)
                punches = emp.get("punches", {}).get(str(day), {})
                first_slot = next(
                    (sl for sl in PUNCH_SLOTS if punches.get(sl)),
                    "")
                if first_slot:
                    set_punch_edited(emp, day, first_slot,
                                     supervisor, reason, time_text)
                    self.data.save()
                self.data.log(
                    "تعديل تحضير رقم %d — %s — يوم %d: «%s» ← "
                    "«%s» — السبب: %s"
                    % (number, name, day, old, status, reason),
                    source=source)
                return {"ok": True, "undoable": False,
                        "message": "تم التعديل: رقم %d — %s — "
                                   "يوم %d: «%s» ← «%s» ✓"
                                   % (number, name, day, old,
                                      status)}
            if mode == "cancel":
                which = op.get("cancel_which")
                if which not in ("morning", "evening", "noon",
                                 "all"):
                    return {"ok": False,
                            "message": "اختر ما يُلغى بالشفت "
                                       "أو اليوم كاملاً."}
                result = self.data.cancel_attendance_verified(
                    idx, day, which, source=source,
                    date=self._today())
                if not result.get("ok"):
                    return {"ok": False,
                            "message": result.get(
                                "reason", "لم يُلغَ شيء.")}
                self.data.log(
                    "إلغاء تحضير رقم %d — %s — يوم %d — السبب: %s"
                    % (number, name, day, reason), source=source)
                return {"ok": True, "undoable": False,
                        "message": result["text"] + " ✓"}
        except SaveError:
            return {"ok": False,
                    "message": "لم يُحفظ التعديل على القرص، "
                               "فلم يُسجل شيء. أعد المحاولة."}
        return {"ok": False, "message": "اختر نوع التعديل."}

    def _webapp_edit_times(self, idx, number, name, day, op,
                           supervisor, source, reason, time_text):
        emp = self.data.employees[idx]
        raw = op.get("times") or {}
        new_times = {}
        for slot in ("in1", "out1", "in2", "out2"):
            value = str(raw.get(slot) or "").strip()
            if value:
                parsed = parse_clock_time(value)
                if not parsed:
                    return {"ok": False,
                            "message": "وقت غير صحيح في خانة "
                                       "من الخانات، اكتبه "
                                       "ساعة:دقائق مثل 09:05."}
                new_times[slot] = parsed
            else:
                new_times[slot] = ""
        punches = emp.setdefault("punches", {}).setdefault(
            str(day), {})
        old_times = {slot: punches.get(slot, "")
                     for slot in new_times}
        if old_times == new_times:
            return {"ok": False,
                    "message": "الأوقات كما هي، لم يتغير شيء."}
        snapshot = copy.deepcopy(emp)
        try:
            for slot, value in new_times.items():
                if value:
                    punches[slot] = value
                else:
                    punches.pop(slot, None)
            result = self.data._recalc_day(
                idx, day, source=source, clear_if_no_events=True)
            final = emp.get("punches", {}).get(str(day), {})
            changed_values = {v for sl, v in new_times.items()
                              if v and v != old_times[sl]}
            for slot in ("in1", "out1", "in2", "out2"):
                if final.get(slot) in changed_values:
                    set_punch_by(emp, day, slot, source)
                    set_punch_edited(emp, day, slot, supervisor,
                                     reason, time_text)
            corrections = emp.setdefault("corrections", {})
            if not isinstance(corrections, dict):
                corrections = emp["corrections"] = {}
            items = corrections.setdefault(str(day), [])
            if not isinstance(items, list):
                items = corrections[str(day)] = []
            items.append({
                "kind": "edit_times", "actual": "",
                "slot": "", "corrected_at": time_text,
                "by": supervisor, "reason": reason})
            self.data.save()
            fresh, _fp = self.data._read_fresh()
            period = self.data._sheet2(fresh).get(
                "periods", {}).get(
                period_key(self.data.year, self.data.month)) or {}
            emps = period.get("employees") or []
            disk_p = (emps[idx].get("punches", {}).get(
                str(day), {}) if idx < len(emps) else {})
            for slot in ("in1", "out1", "in2", "out2"):
                if (disk_p.get(slot, "") or "") != \
                        (final.get(slot, "") or ""):
                    raise SaveError("قراءة التحقق لا تطابق الأوقات")
        except SaveError:
            self.data.employees[idx] = snapshot
            raise
        self.data.log(
            "تعديل أوقات رقم %d — %s — يوم %d — السبب: %s"
            % (number, name, day, reason), source=source)
        status = emp.get("days", {}).get(str(day), "")
        return {"ok": True, "undoable": False,
                "message": "تم تعديل أوقات رقم %d — %s — يوم %d "
                           "(معدّل) — حالته الآن %s ✓"
                           % (number, name, day,
                              status or "بلا حالة")}

    @staticmethod
    def _webapp_day_snapshot(emp, day):
        return {
            "punches": copy.deepcopy(
                emp.get("punches", {}).get(str(day), {})),
            "status": emp.get("days", {}).get(str(day), ""),
            "times": emp.get("times", {}).get(str(day)),
            "absences": copy.deepcopy(shift_absences_of(emp, day)),
            "marked_by": emp.get("marked_by", {}).get(str(day)),
            "punch_by": copy.deepcopy(
                (emp.get("punch_by") or {}).get(str(day), {})),
            "punch_edited": copy.deepcopy(
                (emp.get("punch_edited") or {}).get(str(day), {})),
            "exit_reason_by": (emp.get("exit_reason_by") or {}).get(
                str(day)),
        }

    @staticmethod
    def _webapp_day_restore(emp, day, restore):
        emp.setdefault("punches", {})[str(day)] = copy.deepcopy(
            restore.get("punches") or {})
        emp.setdefault("days", {})[str(day)] = \
            restore.get("status") or ""
        if restore.get("times"):
            emp.setdefault("times", {})[str(day)] = restore["times"]
        else:
            emp.setdefault("times", {}).pop(str(day), None)
        absences = restore.get("absences") or {}
        if absences:
            emp.setdefault("shift_absences", {})[str(day)] = \
                copy.deepcopy(absences)
        elif isinstance(emp.get("shift_absences"), dict):
            emp["shift_absences"].pop(str(day), None)
            if not emp["shift_absences"]:
                emp.pop("shift_absences", None)
        if restore.get("marked_by"):
            emp.setdefault("marked_by", {})[str(day)] = \
                restore["marked_by"]
        else:
            emp.setdefault("marked_by", {}).pop(str(day), None)
        pop_punch_meta(emp, day)
        for slot, src in (restore.get("punch_by") or {}).items():
            set_punch_by(emp, day, slot, src)
        for slot, item in (restore.get("punch_edited")
                           or {}).items():
            if isinstance(item, dict):
                set_punch_edited(emp, day, slot, item.get("by", ""),
                                 item.get("reason", ""),
                                 item.get("at", ""))
        if restore.get("exit_reason_by"):
            emp.setdefault("exit_reason_by", {})[str(day)] = \
                restore["exit_reason_by"]
        elif isinstance(emp.get("exit_reason_by"), dict):
            emp["exit_reason_by"].pop(str(day), None)

    def _webapp_bulk(self, op, supervisor, source, op_dt, now):
        """تحضير جماعي من الصفحة: مجموعة عمال وإجراء واحد
        (دخول/خروج/غياب) بتأكيد واحد، وكل عامل بمنطق الكشف
        نفسه وحفظه المتحقق، والتراجع جماعي يعيد كل عامل كما
        كان قبل العملية. لا «تم» إلا بعد حفظ من سُجل فعلاً."""
        bulk_action = op.get("bulk_action", "")
        if bulk_action not in ("entry", "exit", "absent"):
            return {"ok": False, "message": "إجراء جماعي غير معروف."}
        ids = []
        for raw in op.get("worker_ids") or []:
            try:
                number = int(raw)
            except (TypeError, ValueError):
                continue
            if 1001 <= number <= 1100 and number not in ids:
                ids.append(number)
        if not ids:
            return {"ok": False,
                    "message": "لم يُحدد أي عامل للتحضير الجماعي."}
        if len(ids) > 100:
            return {"ok": False,
                    "message": "المجموعة أكبر من 100 عامل."}
        day = op_dt.day
        if bulk_action == "entry":
            confirmed_ids = set()
            for raw in op.get("off_shift_confirmed_ids") or []:
                try:
                    confirmed_ids.add(int(raw))
                except (TypeError, ValueError):
                    pass
            odd = []
            for number in ids:
                idx = number - NUMBER_BASE
                if number in confirmed_ids or not (
                        0 <= idx < len(self.data.employees)):
                    continue
                info = self.data.off_shift_info(
                    idx, day, op_dt.strftime("%H:%M"))
                if info:
                    odd.append(info)
            if odd:
                return {"ok": False, "needs_confirm": True,
                        "off_shift": odd,
                        "message": "⚠️ في المجموعة %d في غير "
                                   "دوامهم: %s. لم يُسجل شيء؛ "
                                   "استبعدهم أو أكّد الكل من "
                                   "الصفحة."
                                   % (len(odd), "، ".join(
                                       "%s (%d)" % (o["name"],
                                                    o["number"])
                                       for o in odd))}
        restore = {}
        done, failed = [], []
        for number in ids:
            idx = number - NUMBER_BASE
            if not (0 <= idx < len(self.data.employees)) or not \
                    self.data.employees[idx].get("name", "").strip():
                failed.append("%d: غير موجود في الكشف" % number)
                continue
            restore[str(number)] = self._webapp_day_snapshot(
                self.data.employees[idx], day)
            sub = dict(op)
            sub.update({"action": bulk_action, "worker_id": number,
                        "worker_ids": [], "bulk_action": "",
                        "off_shift_confirmed": 1,
                        "absent_scope": "full"
                        if bulk_action == "absent" else ""})
            result = self._apply_webapp_op_inner(sub, now)
            if result.get("ok"):
                done.append(number)
            else:
                restore.pop(str(number), None)
                failed.append("%s (%d): %s" % (
                    self.data.employees[idx]["name"], number,
                    result.get("message", "لم يُسجل")))
        verb = {"entry": "دخول", "exit": "خروج",
                "absent": "غياب"}[bulk_action]
        if not done:
            return {"ok": False,
                    "message": "لم يُسجل %s أي عامل: %s"
                               % (verb, "؛ ".join(failed[:4]))}
        self.data.log(
            "تحضير جماعي من صفحة الحضور: %s %d عامل يوم %d (%d/%d)"
            % (verb, len(done), day, self.data.month,
               self.data.year), source=source)
        message = "تم تسجيل %s %d عاملاً جماعياً الساعة %s." % (
            verb, len(done),
            arabic_clock(op_dt.strftime("%H:%M")))
        if failed:
            message += " ولم يُسجل %d: %s" % (
                len(failed), "؛ ".join(failed[:4]))
        return {"ok": True, "undoable": True, "day": day,
                "time_text": op_dt.strftime("%H:%M"),
                "bulk_restore": restore, "bulk_done": done,
                "message": message[:480]}

    def _webapp_undo_bulk(self, op, source, op_dt, now):
        """تراجع جماعي: يعيد كل عامل سُجل في العملية الجماعية
        إلى حالته قبلها، بحفظ متحقق بقراءة القرص."""
        original = self._webapp_done_store().get(
            str(op.get("undo_of", "")))
        if not original or not original.get("ok") \
                or original.get("action") != "bulk" \
                or not original.get("bulk_restore"):
            return {"ok": False,
                    "message": "لا عملية جماعية صالحة للتراجع عنها."}
        if str(original.get("supervisor_id")) != str(
                op.get("supervisor_id")):
            return {"ok": False,
                    "message": "التراجع لصاحب العملية وحده."}
        if now.timestamp() * 1000 - int(original.get("at_ms") or 0) \
                > 10 * 60 * 1000:
            return {"ok": False,
                    "message": "فات وقت التراجع الجماعي، عدّل من "
                               "«تعديل تحضير عامل»."}
        day = int(original.get("day") or op_dt.day)
        restore = original["bulk_restore"]
        snapshots = {}
        try:
            for raw, snap in restore.items():
                idx = int(raw) - NUMBER_BASE
                if not (0 <= idx < len(self.data.employees)):
                    continue
                snapshots[idx] = copy.deepcopy(
                    self.data.employees[idx])
                self._webapp_day_restore(
                    self.data.employees[idx], day, snap)
            self.data.save()
            fresh, _fp = self.data._read_fresh()
            year, month = Data._period_of_date(op_dt.date())
            period = self.data._sheet2(fresh).get(
                "periods", {}).get(period_key(year, month)) or {}
            emps = period.get("employees") or []
            for raw, snap in restore.items():
                idx = int(raw) - NUMBER_BASE
                disk = emps[idx] if 0 <= idx < len(emps) else {}
                if disk.get("punches", {}).get(str(day), {}) != \
                        (snap.get("punches") or {}) or \
                        disk.get("days", {}).get(str(day), "") != \
                        (snap.get("status") or ""):
                    raise SaveError("قراءة التحقق لا تجد العودة")
        except SaveError:
            for idx, snap in snapshots.items():
                self.data.employees[idx] = snap
            raise
        self.data.log(
            "تراجع جماعي من صفحة الحضور: عاد %d عاملاً كما كانوا "
            "يوم %d" % (len(restore), day), source=source)
        return {"ok": True, "undoable": False, "day": day,
                "message": "تم التراجع الجماعي: عاد %d عاملاً "
                           "كما كانوا قبل العملية." % len(restore)}

    def _webapp_scan(self, op):
        """قراءة رقم البطاقة المطبوع من إطار كاميرا الصفحة.

        يرجع الرقم والاسم للتأكيد فقط، ولا يسجل أي حضور؛
        التسجيل بضغطة المشرف بعد ظهور الاسم كالمعتاد."""
        image = str(op.get("image") or "")
        match = re.match(
            r"data:image/(jpeg|png);base64,([A-Za-z0-9+/=]+)$", image)
        if not match or len(image) > 450000:
            return {"ok": False, "message": "صورة المسح غير سليمة."}
        try:
            raw = base64.b64decode(match.group(2), validate=True)
        except Exception:
            return {"ok": False, "message": "صورة المسح غير سليمة."}
        if not raw or len(raw) > 340000:
            return {"ok": False, "message": "صورة المسح غير سليمة."}
        suffix = ".jpg" if match.group(1) == "jpeg" else ".png"
        tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        try:
            tmp.write(raw)
            tmp.close()
            try:
                number = read_scan_frame(tmp.name)
            except RuntimeError as exc:
                return {"ok": False, "message": str(exc)}
        finally:
            try:
                tmp.close()
            except Exception:
                pass
            try:
                os.remove(tmp.name)
            except OSError:
                pass
        if not number:
            return {"ok": False,
                    "message": "لم يُقرأ الرقم بعد، قرّب البطاقة "
                               "وثبّتها داخل الإطار الأخضر…"}
        idx = number - NUMBER_BASE
        employees = self.data.employees
        if not (0 <= idx < len(employees)) or not \
                employees[idx].get("name", "").strip():
            return {"ok": False,
                    "message": "قُرئ الرقم %d وهو غير موجود في الكشف."
                               % number}
        return {"ok": True, "worker_id": number,
                "worker_name": employees[idx]["name"],
                "message": "قُرئ الرقم %d." % number}

    def _webapp_note(self, number, op, supervisor, source, op_dt):
        """ملاحظة من صفحة الحضور: worker_id صفر لملاحظة اليوم
        (في إعدادات ملاحظات اليوم) أو رقم عامل لملاحظته (في
        بيانات العامل نفسه)، باسم المشرف ووقت الإنشاء، وحفظ
        متحقق بقراءة القرص قبل أي «تم»، وسجل في سجل البرنامج."""
        text = str(op.get("note") or "").strip()
        if not text:
            return {"ok": False,
                    "message": "الملاحظة فارغة، فلم يُسجل شيء."}
        if len(text) > 500:
            return {"ok": False,
                    "message": "الملاحظة أطول من 500 حرف، "
                               "فلم يُسجل شيء. اختصرها."}
        request_id = str(op.get("request_id", "") or "")
        note_id = ("note-%s" % request_id if request_id
                   else "note-%s" % secrets.token_hex(8))
        date_iso = op_dt.date().isoformat()
        record = {"id": note_id, "text": text, "by": supervisor,
                  "at": op_dt.isoformat(timespec="seconds"),
                  "date": date_iso, "request_id": request_id}
        base = {"ok": True, "undoable": True, "day": op_dt.day,
                "time_text": op_dt.strftime("%H:%M"),
                "note_id": note_id, "note_date": date_iso}
        if number == 0:
            store = self.settings.get("webapp_day_notes")
            if not isinstance(store, dict):
                store = {}
                self.settings["webapp_day_notes"] = store
            items = store.get(date_iso)
            if not isinstance(items, list):
                items = []
                store[date_iso] = items
            if any(isinstance(item, dict)
                   and item.get("id") == note_id for item in items):
                return dict(base, message="تم حفظ ملاحظة اليوم.")
            previous = copy.deepcopy(store)
            items.append(record)
            try:
                self.save_settings()
                with open(BOT_FILE, encoding="utf-8") as fh:
                    disk = json.load(fh)
                disk_items = (disk.get("webapp_day_notes") or {}).get(
                    date_iso) or []
                if note_id not in [item.get("id") for item in disk_items
                                   if isinstance(item, dict)]:
                    raise SaveError("قراءة التحقق لا تجد ملاحظة اليوم")
            except Exception:
                self.settings["webapp_day_notes"] = previous
                return {"ok": False,
                        "message": "لم تُحفظ ملاحظة اليوم على القرص، "
                                   "فلم يُسجل شيء. أعد المحاولة."}
            try:
                self.data.log(
                    "ملاحظة يوم %s من صفحة الحضور: %s"
                    % (date_iso, text), source=source)
            except Exception:
                pass
            return dict(base, message="تم حفظ ملاحظة اليوم.")
        idx = number - NUMBER_BASE
        if not (0 <= idx < len(self.data.employees)) or not \
                self.data.employees[idx].get("name", "").strip():
            return {"ok": False,
                    "message": "رقم العامل %d غير موجود في الكشف."
                               % number}
        emp = self.data.employees[idx]
        name = emp["name"]
        notes = emp.get("notes")
        if not isinstance(notes, list):
            notes = []
            emp["notes"] = notes
        if any(isinstance(item, dict)
               and item.get("id") == note_id for item in notes):
            return dict(base, message="تم حفظ ملاحظة %s (%d)."
                        % (name, number))
        notes.append(record)
        try:
            self.data.save()
            fresh, _fp = self.data._read_fresh()
            year, month = Data._period_of_date(op_dt.date())
            period = self.data._sheet2(fresh).get("periods", {}).get(
                period_key(year, month)) or {}
            emps = period.get("employees") or []
            disk = emps[idx] if 0 <= idx < len(emps) else {}
            if note_id not in [item.get("id")
                               for item in disk.get("notes") or []
                               if isinstance(item, dict)]:
                raise SaveError("قراءة التحقق لا تجد ملاحظة العامل")
        except Exception:
            emp["notes"] = [item for item in notes
                            if not (isinstance(item, dict)
                                    and item.get("id") == note_id)]
            if not emp["notes"]:
                emp.pop("notes", None)
            return {"ok": False,
                    "message": "لم تُحفظ ملاحظة %s (%d) على القرص، "
                               "فلم يُسجل شيء. أعد المحاولة."
                               % (name, number)}
        try:
            self.data.log(
                "ملاحظة رقم %d — %s من صفحة الحضور: %s"
                % (number, name, text), source=source)
        except Exception:
            pass
        return dict(base, message="تم حفظ ملاحظة %s (%d)."
                    % (name, number))

    def _webapp_undo_note(self, number, op, source, now):
        """تراجع عن ملاحظة صاحبها وحده خلال 10 دقائق من وصولها
        للبرنامج: تُحذف من مكانها نفسه بحفظ متحقق بقراءة القرص."""
        original = self._webapp_done_store().get(
            str(op.get("undo_of", "")))
        if not original or not original.get("ok") \
                or original.get("action") != "note" \
                or not original.get("note_id"):
            return {"ok": False,
                    "message": "لا ملاحظة صالحة للتراجع عنها."}
        if str(original.get("supervisor_id")) != str(
                op.get("supervisor_id")):
            return {"ok": False,
                    "message": "التراجع لصاحب العملية وحده."}
        try:
            original_number = int(original.get("worker_id") or 0)
        except (TypeError, ValueError):
            original_number = 0
        if number != original_number:
            return {"ok": False,
                    "message": "رقم العامل لا يطابق صاحب الملاحظة."}
        if now.timestamp() * 1000 - int(original.get("at_ms") or 0) \
                > 10 * 60 * 1000:
            return {"ok": False,
                    "message": "فات وقت التراجع عن الملاحظة."}
        note_id = str(original["note_id"])
        date_iso = str(original.get("note_date") or
                       now.date().isoformat())
        try:
            note_date = datetime.date.fromisoformat(date_iso)
        except ValueError:
            note_date = now.date()
            date_iso = note_date.isoformat()
        if original_number == 0:
            store = self.settings.get("webapp_day_notes")
            items = store.get(date_iso) if isinstance(
                store, dict) else None
            if not isinstance(items, list) or note_id not in [
                    item.get("id") for item in items
                    if isinstance(item, dict)]:
                return {"ok": False,
                        "message": "ملاحظة اليوم غير موجودة الآن."}
            previous = copy.deepcopy(store)
            store[date_iso] = [
                item for item in items
                if not (isinstance(item, dict)
                        and item.get("id") == note_id)]
            if not store[date_iso]:
                store.pop(date_iso, None)
            try:
                self.save_settings()
                with open(BOT_FILE, encoding="utf-8") as fh:
                    disk = json.load(fh)
                disk_items = (disk.get("webapp_day_notes") or {}).get(
                    date_iso) or []
                if note_id in [item.get("id") for item in disk_items
                               if isinstance(item, dict)]:
                    raise SaveError("قراءة التحقق تجد الملاحظة باقية")
            except Exception:
                self.settings["webapp_day_notes"] = previous
                return {"ok": False,
                        "message": "لم يُحفظ التراجع عن ملاحظة اليوم "
                                   "على القرص. أعد المحاولة."}
            try:
                self.data.log(
                    "تراجع عن ملاحظة يوم %s من صفحة الحضور" % date_iso,
                    source=source)
            except Exception:
                pass
            return {"ok": True, "undoable": False,
                    "day": note_date.day,
                    "message": "تم التراجع: حُذفت ملاحظة اليوم."}
        idx = original_number - NUMBER_BASE
        with self.data.period_context(note_date):
            if not (0 <= idx < len(self.data.employees)):
                return {"ok": False,
                        "message": "رقم العامل %d غير موجود في الكشف."
                                   % original_number}
            emp = self.data.employees[idx]
            name = emp.get("name", "")
            notes = emp.get("notes")
            if not isinstance(notes, list) or note_id not in [
                    item.get("id") for item in notes
                    if isinstance(item, dict)]:
                return {"ok": False,
                        "message": "ملاحظة %s (%d) غير موجودة الآن."
                                   % (name, original_number)}
            previous_notes = copy.deepcopy(notes)
            emp["notes"] = [
                item for item in notes
                if not (isinstance(item, dict)
                        and item.get("id") == note_id)]
            if not emp["notes"]:
                emp.pop("notes", None)
            try:
                self.data.save()
                fresh, _fp = self.data._read_fresh()
                year, month = Data._period_of_date(note_date)
                period = self.data._sheet2(fresh).get(
                    "periods", {}).get(period_key(year, month)) or {}
                emps = period.get("employees") or []
                disk = emps[idx] if 0 <= idx < len(emps) else {}
                if note_id in [item.get("id")
                               for item in disk.get("notes") or []
                               if isinstance(item, dict)]:
                    raise SaveError("قراءة التحقق تجد الملاحظة باقية")
            except Exception:
                emp["notes"] = previous_notes
                return {"ok": False,
                        "message": "لم يُحفظ التراجع عن ملاحظة %s (%d) "
                                   "على القرص. أعد المحاولة."
                                   % (name, original_number)}
            try:
                self.data.log(
                    "تراجع عن ملاحظة رقم %d — %s من صفحة الحضور"
                    % (original_number, name), source=source)
            except Exception:
                pass
            return {"ok": True, "undoable": False,
                    "day": note_date.day,
                    "message": "تم التراجع: حُذفت ملاحظة %s (%d)."
                               % (name, original_number)}

    def _webapp_last_op(self, emp, day):
        """آخر عملية مسجلة للعامل اليوم وحده: دخول أو خروج أو
        غياب، بترتيب الشفت لا بإلغاء اليوم كاملاً."""
        punches = emp.get("punches", {}).get(str(day), {})
        absences = shift_absences_of(emp, day)
        status = emp.get("days", {}).get(str(day), "")
        if punches.get("out2"):
            return {"kind": "punch", "slot": "out2",
                    "label": "خروج %s" % arabic_clock(punches["out2"])}
        if punches.get("in2"):
            return {"kind": "punch", "slot": "in2",
                    "label": "دخول الفترة الثانية %s"
                             % arabic_clock(punches["in2"])}
        if "evening" in absences:
            return {"kind": "absence", "scope": "evening",
                    "label": "غياب الفترة الثانية"}
        if punches.get("out1"):
            return {"kind": "punch", "slot": "out1",
                    "label": "خروج %s" % arabic_clock(punches["out1"])}
        if punches.get("in1"):
            return {"kind": "punch", "slot": "in1",
                    "label": "دخول %s" % arabic_clock(punches["in1"])}
        if "morning" in absences:
            return {"kind": "absence", "scope": "morning",
                    "label": "غياب صباحي"}
        if status == "غائب":
            return {"kind": "absence", "scope": "full",
                    "label": "غياب اليوم"}
        if status == "حاضر":
            return {"kind": "status", "scope": "full",
                    "label": "حاضر كامل"}
        return None

    def _webapp_cancel_last(self, idx, number, name, day, op,
                            source, op_dt):
        """إلغاء آخر تحضيرة للعامل اليوم فقط وبقاء بقية يومه،
        بحفظ متحقق بقراءة القرص، والتراجع يعيدها كما كانت."""
        emp = self.data.employees[idx]
        last = self._webapp_last_op(emp, day)
        if not last:
            return {"ok": False,
                    "message": "لا تحضيرة مسجلة لـ%s (%d) اليوم "
                               "لإلغائها." % (name, number)}
        restore = {
            "punches": copy.deepcopy(
                emp.get("punches", {}).get(str(day), {})),
            "status": emp.get("days", {}).get(str(day), ""),
            "times": emp.get("times", {}).get(str(day)),
            "absences": copy.deepcopy(shift_absences_of(emp, day)),
            "marked_by": emp.get("marked_by", {}).get(str(day)),
            "punch_by": copy.deepcopy(
                (emp.get("punch_by") or {}).get(str(day), {})),
            "punch_edited": copy.deepcopy(
                (emp.get("punch_edited") or {}).get(str(day), {})),
            "exit_reason_by": (emp.get("exit_reason_by") or {}).get(
                str(day)),
        }
        snapshot = copy.deepcopy(emp)
        try:
            punches = emp.setdefault("punches", {}).setdefault(
                str(day), {})
            if last["kind"] == "punch":
                punches.pop(last["slot"], None)
                pop_punch_meta(emp, day, (last["slot"],))
                self.data._recalc_day(
                    idx, day, source=source, clear_if_no_events=True)
                # غياب شفت باقٍ بعد إلغاء دخول الشفت الآخر يبقى
                if shift_absences_of(emp, day) and not \
                        self.data._punch_events(
                            emp.get("punches", {}).get(str(day), {})):
                    emp.setdefault("days", {})[str(day)] = "غائب"
            elif last["kind"] == "absence":
                if last["scope"] in ("morning", "evening"):
                    store_abs = emp.get("shift_absences") or {}
                    entry = dict(shift_absences_of(emp, day))
                    entry.pop(last["scope"], None)
                    if entry:
                        store_abs[str(day)] = entry
                    else:
                        store_abs.pop(str(day), None)
                    if not store_abs:
                        emp.pop("shift_absences", None)
                    remaining = shift_absences_of(emp, day)
                    if self.data._punch_events(punches):
                        self.data._recalc_day(idx, day, source=source)
                    else:
                        emp.setdefault("days", {})[str(day)] = (
                            "غائب" if remaining else "")
                else:
                    if isinstance(emp.get("shift_absences"), dict):
                        emp["shift_absences"].pop(str(day), None)
                        if not emp["shift_absences"]:
                            emp.pop("shift_absences", None)
                    emp.setdefault("days", {})[str(day)] = ""
                    emp.setdefault("times", {}).pop(str(day), None)
            else:  # حاضر كامل يدوي
                emp.setdefault("days", {})[str(day)] = ""
                emp.setdefault("times", {}).pop(str(day), None)
            if not emp.get("days", {}).get(str(day)):
                emp.setdefault("marked_by", {}).pop(str(day), None)
            else:
                emp.setdefault("marked_by", {})[str(day)] = source
            self.data.save()
            fresh, _fp = self.data._read_fresh()
            period = self.data._sheet2(fresh).get(
                "periods", {}).get(
                period_key(self.data.year, self.data.month)) or {}
            emps = period.get("employees") or []
            disk = emps[idx] if 0 <= idx < len(emps) else {}
            disk_last = self._webapp_last_op(disk, day)
            if last["kind"] == "punch" and disk.get(
                    "punches", {}).get(str(day), {}).get(last["slot"]):
                raise SaveError("قراءة التحقق تجد العملية باقية")
            if disk_last and disk_last.get("label") == last["label"] \
                    and last["kind"] != "punch":
                raise SaveError("قراءة التحقق تجد العملية باقية")
        except SaveError:
            self.data.employees[idx] = snapshot
            raise
        self.data.log(
            "إلغاء آخر تحضيرة رقم %d — %s — يوم %d: أُلغي %s "
            "من صفحة الحضور وبقيت بقية يومه"
            % (number, name, day, last["label"]), source=source)
        return {"ok": True, "undoable": True, "day": day,
                "restore": restore,
                "message": "تم إلغاء آخر تحضيرة لـ%s (%d): %s، "
                           "وبقيت بقية يومه."
                           % (name, number, last["label"])}

    def _webapp_absent(self, idx, number, name, day, op, source, op_dt):
        scope = op.get("absent_scope") or "full"
        time_text = op_dt.strftime("%H:%M")
        plan, reason = self.data.absence_plan(idx, day)
        if plan == "reject":
            return {"ok": False,
                    "message": "لم يُسجل غياب %s (%d): %s"
                               % (name, number, reason)}
        if scope in ("morning", "evening"):
            if plan != "two":
                return {"ok": False,
                        "message": "لم يُسجل غياب %s (%d): دوامه "
                                   "اليوم فترة واحدة." % (name, number)}
            reject = self.data.shift_absence_reject(idx, day, scope)
            if reject:
                # دخل فعلاً في الشفت: صفحة الحضور لا تلغي دخوله
                # من عندها؛ الإلغاء الصريح من تعديل تحضير عامل.
                return {"ok": False,
                        "message": "لم يُسجل غياب %s (%d): %s"
                                   % (name, number, reject)}
            label = self.data.mark_shift_absence(
                idx, day, scope, source=source, time_text=time_text)
            if not label or not self.data.verify_shift_absence_on_disk(
                    idx, day, scope, date=op_dt.date()):
                return {"ok": False,
                        "message": "لم يُحفظ الغياب على القرص، "
                                   "فلم يُسجل شيء. أعد المحاولة."}
            return {"ok": True, "undoable": True, "day": day,
                    "time_text": time_text,
                    "message": "تم تسجيل %s للعامل %s (%d)."
                               % (label, name, number)}
        # غياب اليوم كاملاً
        if plan == "two":
            # شفتان: الغياب الكامل غياب الشفتين معاً، ولا يلغي
            # دخولاً مسجلاً في أي منهما
            for which in ("morning", "evening"):
                reject = self.data.shift_absence_reject(idx, day, which)
                if reject and "مكرر" not in reject:
                    return {"ok": False,
                            "message": "لم يُسجل غياب %s (%d): %s"
                                       % (name, number, reject)}
            for which in ("morning", "evening"):
                if which not in shift_absences_of(
                        self.data.employees[idx], day):
                    self.data.mark_shift_absence(
                        idx, day, which, source=source,
                        time_text=time_text)
            if not all(self.data.verify_shift_absence_on_disk(
                    idx, day, which, date=op_dt.date())
                    for which in ("morning", "evening")):
                return {"ok": False,
                        "message": "لم يُحفظ الغياب على القرص، "
                                   "فلم يُسجل شيء. أعد المحاولة."}
        else:
            emp = self.data.employees[idx]
            self.data.set_status(emp, day, "غائب", source=source,
                                 number=str(number),
                                 time_text=time_text)
            self.data.save()
            fresh, _fp = self.data._read_fresh()
            year, month = Data._period_of_date(op_dt.date())
            period = self.data._sheet2(fresh).get("periods", {}).get(
                period_key(year, month)) or {}
            emps = period.get("employees") or []
            disk = emps[idx] if 0 <= idx < len(emps) else {}
            if disk.get("days", {}).get(str(day)) != "غائب":
                return {"ok": False,
                        "message": "لم يُحفظ الغياب على القرص، "
                                   "فلم يُسجل شيء. أعد المحاولة."}
            self.data.log("غياب رقم %d — %s — يوم %d (%d/%d) — "
                          "الساعة %s من صفحة الحضور"
                          % (number, name, day, self.data.month,
                             self.data.year, arabic_clock(time_text)),
                          source=source)
        return {"ok": True, "undoable": True, "day": day,
                "time_text": time_text,
                "message": "تم تسجيل غياب %s (%d) اليوم كاملاً."
                           % (name, number)}

    def _webapp_undo(self, idx, number, name, op, source, now):
        store = self._webapp_done_store()
        original = store.get(str(op.get("undo_of", "")))
        if not original or not original.get("ok") \
                or original.get("action") == "undo":
            return {"ok": False,
                    "message": "لا عملية صالحة للتراجع عنها."}
        if str(original.get("supervisor_id")) != str(
                op.get("supervisor_id")):
            return {"ok": False,
                    "message": "التراجع لصاحب العملية وحده."}
        if now.timestamp() * 1000 - int(original.get("at_ms") or 0) \
                > 10 * 60 * 1000:
            return {"ok": False,
                    "message": "فات وقت التراجع، عدّل من «تعديل "
                               "تحضير عامل»."}
        day = int(original.get("day") or now.day)
        time_text = original.get("time_text", "")
        emp = self.data.employees[idx]
        punches = emp.get("punches", {}).get(str(day), {})
        action = original.get("action")
        if action == "entry":
            slot = "in2" if punches.get("in2") == time_text else "in1"
            if punches.get(slot) != time_text or \
                    punches.get("out1") or punches.get("out2"):
                return {"ok": False,
                        "message": "تغيّرت حالة العامل بعد الدخول، "
                                   "فلا تراجع تلقائياً."}
            periods = self.data.effective_periods(emp, day)
            which = ("evening" if slot == "in2" else
                     "morning" if len(periods) == 2 else "noon")
            res = self.data.cancel_attendance_verified(
                idx, day, which, source=source)
            if not res.get("ok"):
                return {"ok": False, "message": res.get("reason", "")}
            return {"ok": True, "undoable": False, "day": day,
                    "message": "تم التراجع: أُلغي دخول %s (%d) %s."
                               % (name, number, arabic_clock(time_text))}
        if action == "exit":
            slot = "out2" if punches.get("out2") == time_text else "out1"
            if punches.get(slot) != time_text:
                return {"ok": False,
                        "message": "تغيّرت حالة العامل بعد الخروج، "
                                   "فلا تراجع تلقائياً."}
            snapshot = copy.deepcopy(emp)
            try:
                punches.pop(slot, None)
                pop_punch_meta(emp, day, (slot,))
                self.data._recalc_day(idx, day, source=source)
                emp.setdefault("marked_by", {})[str(day)] = source
                self.data.save()
                fresh, _fp = self.data._read_fresh()
                period = self.data._sheet2(fresh).get(
                    "periods", {}).get(
                    period_key(self.data.year, self.data.month)) or {}
                emps = period.get("employees") or []
                disk = emps[idx] if 0 <= idx < len(emps) else {}
                if disk.get("punches", {}).get(str(day), {}).get(slot):
                    raise SaveError("قراءة التحقق تجد الخروج باقياً")
            except SaveError:
                self.data.employees[idx] = snapshot
                raise
            self.data.log(
                "تراجع عن خروج رقم %d — %s — يوم %d: أُلغي خروج %s "
                "من صفحة الحضور" % (number, name, day,
                                     arabic_clock(time_text)),
                source=source)
            return {"ok": True, "undoable": False, "day": day,
                    "message": "تم التراجع: أُلغي خروج %s (%d)، "
                               "وهو داخل الآن." % (name, number)}
        if action == "cancel_last":
            restore = original.get("restore") or {}
            snapshot = copy.deepcopy(emp)
            try:
                emp.setdefault("punches", {})[str(day)] = copy.deepcopy(
                    restore.get("punches") or {})
                emp.setdefault("days", {})[str(day)] = \
                    restore.get("status") or ""
                if restore.get("times"):
                    emp.setdefault("times", {})[str(day)] = \
                        restore["times"]
                else:
                    emp.setdefault("times", {}).pop(str(day), None)
                absences = restore.get("absences") or {}
                if absences:
                    emp.setdefault("shift_absences", {})[str(day)] = \
                        copy.deepcopy(absences)
                elif isinstance(emp.get("shift_absences"), dict):
                    emp["shift_absences"].pop(str(day), None)
                    if not emp["shift_absences"]:
                        emp.pop("shift_absences", None)
                if restore.get("marked_by"):
                    emp.setdefault("marked_by", {})[str(day)] = \
                        restore["marked_by"]
                pop_punch_meta(emp, day)
                for slot, src in (restore.get("punch_by")
                                  or {}).items():
                    set_punch_by(emp, day, slot, src)
                for slot, item in (restore.get("punch_edited")
                                   or {}).items():
                    if isinstance(item, dict):
                        set_punch_edited(
                            emp, day, slot, item.get("by", ""),
                            item.get("reason", ""), item.get("at", ""))
                self.data.save()
                fresh, _fp = self.data._read_fresh()
                period = self.data._sheet2(fresh).get(
                    "periods", {}).get(
                    period_key(self.data.year, self.data.month)) or {}
                emps = period.get("employees") or []
                disk = emps[idx] if 0 <= idx < len(emps) else {}
                if disk.get("punches", {}).get(str(day), {}) != \
                        (restore.get("punches") or {}):
                    raise SaveError("قراءة التحقق لا تجد التحضيرة عائدة")
            except SaveError:
                self.data.employees[idx] = snapshot
                raise
            self.data.log(
                "تراجع عن إلغاء آخر تحضيرة رقم %d — %s — يوم %d "
                "من صفحة الحضور" % (number, name, day), source=source)
            return {"ok": True, "undoable": False, "day": day,
                    "message": "تم التراجع: عادت آخر تحضيرة "
                               "لـ%s (%d) كما كانت." % (name, number)}
        if action == "absent":
            scope = original.get("absent_scope") or "full"
            if punches.get("in1") or punches.get("in2"):
                return {"ok": False,
                        "message": "دخل العامل بعد الغياب، "
                                   "فلا تراجع تلقائياً."}
            snapshot = copy.deepcopy(emp)
            try:
                if scope in ("morning", "evening"):
                    store_abs = emp.get("shift_absences") or {}
                    entry = dict(shift_absences_of(emp, day))
                    entry.pop(scope, None)
                    if entry:
                        store_abs[str(day)] = entry
                    else:
                        store_abs.pop(str(day), None)
                    if not store_abs:
                        emp.pop("shift_absences", None)
                    remaining = shift_absences_of(emp, day)
                    emp.setdefault("days", {})[str(day)] = (
                        "غائب" if remaining else "")
                else:
                    if isinstance(emp.get("shift_absences"), dict):
                        emp["shift_absences"].pop(str(day), None)
                        if not emp["shift_absences"]:
                            emp.pop("shift_absences", None)
                    emp.setdefault("days", {})[str(day)] = ""
                    emp.setdefault("times", {}).pop(str(day), None)
                if not emp.get("days", {}).get(str(day)):
                    emp.setdefault("marked_by", {}).pop(str(day), None)
                self.data.save()
                fresh, _fp = self.data._read_fresh()
                period = self.data._sheet2(fresh).get(
                    "periods", {}).get(
                    period_key(self.data.year, self.data.month)) or {}
                emps = period.get("employees") or []
                disk = emps[idx] if 0 <= idx < len(emps) else {}
                if scope in ("morning", "evening"):
                    if scope in shift_absences_of(disk, day):
                        raise SaveError("قراءة التحقق تجد الغياب باقياً")
                elif disk.get("days", {}).get(str(day)) == "غائب":
                    raise SaveError("قراءة التحقق تجد الغياب باقياً")
            except SaveError:
                self.data.employees[idx] = snapshot
                raise
            self.data.log(
                "تراجع عن غياب رقم %d — %s — يوم %d من صفحة الحضور"
                % (number, name, day), source=source)
            return {"ok": True, "undoable": False, "day": day,
                    "message": "تم التراجع: أُلغي غياب %s (%d)."
                               % (name, number)}
        return {"ok": False, "message": "لا تراجع لهذه العملية."}

    def _webapp_post(self, path, body, timeout=8):
        req = urllib.request.Request(
            WEBAPP_URL.rstrip("/") + path,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def webapp_tick(self):
        """من الخيط الرئيسي كل بضع ثوانٍ: لقطة اليوم والإعدادات
        ونتائج العمليات إلى الخدمة في خيط خلفي، والعمليات
        المعلقة تعود لطابور البوت فتُنفذ في الخيط الرئيسي."""
        if not self.running:
            return
        secret = self.settings.get("webapp_secret", "")
        pair_code = self.settings.get("webapp_pair_code", "")
        if not secret and not pair_code:
            # كود ربط مكتوب بجانب البرنامج عند الإطلاق: يرتبط
            # وحده دون أن يكتب المدير شيئاً في الإعدادات.
            try:
                with open(os.path.join(BASE, "webapp_pair_code.txt"),
                          encoding="utf-8") as fh:
                    pair_code = fh.read().strip()
            except OSError:
                pair_code = ""
        if not secret and not pair_code:
            return
        with self._webapp_lock:
            if self._webapp_thread is not None and \
                    self._webapp_thread.is_alive():
                return
            results = list(self._webapp_results)
            self._webapp_results = []
            try:
                snapshot = self.webapp_snapshot()
            except Exception:
                snapshot = None
            config = self.webapp_config()
            # لا نعيد إرسال الإعدادات والحالة بلا تغيير في كل
            # مزامنة: يكفي نبض كل 10 ثوانٍ لبقاء «متصل» صادقاً،
            # وأي تغيير أو نتيجة عملية يُرسل فوراً.
            now_ts = time.time()
            snap_key = json.dumps(snapshot, ensure_ascii=False,
                                  sort_keys=True) if snapshot else ""
            conf_key = json.dumps(config, ensure_ascii=False,
                                  sort_keys=True)
            heartbeat = now_ts - getattr(
                self, "_webapp_sent_at", 0) >= 10
            if not heartbeat and not results:
                if snap_key == getattr(self, "_webapp_snap_key", None):
                    snapshot = None
                if conf_key == getattr(self, "_webapp_conf_key", None):
                    config = None
            self._webapp_snap_key = snap_key
            self._webapp_conf_key = conf_key
            if snapshot is not None or config is not None or results:
                self._webapp_sent_at = now_ts
            self._webapp_thread = threading.Thread(
                target=self._webapp_sync_worker,
                args=(secret, pair_code, config, snapshot, results),
                daemon=True)
            self._webapp_thread.start()

    def _webapp_sync_worker(self, secret, pair_code, config,
                            snapshot, results):
        try:
            if pair_code:
                if not secret:
                    secret = secrets.token_hex(32)
                res = self._webapp_post(
                    "/api/pc/pair",
                    {"code": pair_code, "secret": secret})
                if not res.get("ok"):
                    self.data.log(
                        "فشل ربط صفحة الحضور: %s"
                        % res.get("message", res.get("code", "")),
                        source="البوت")
                    return
                self.settings["webapp_secret"] = secret
                self.settings["webapp_pair_code"] = ""
                self.save_settings()
                try:
                    os.remove(os.path.join(
                        BASE, "webapp_pair_code.txt"))
                except OSError:
                    pass
                self.data.log("تم ربط برنامج الكمبيوتر بصفحة الحضور",
                              source="البوت")
            res = self._webapp_post("/api/pc/sync", {
                "secret": secret, "config": config,
                "state": snapshot, "results": results})
            for op in res.get("ops", []):
                if op.get("action") == "scan":
                    # القراءة في خيط خلفي: لا تحبس الواجهة ولا البوت.
                    threading.Thread(
                        target=self._webapp_scan_worker, args=(op,),
                        daemon=True).start()
                else:
                    self.queue.put(("webapp", op))
        except Exception:
            # انقطاع الخدمة/النت لا يحبس البوت ولا الواجهة؛
            # النتائج التي لم تصل تعود للطابور في المحاولة التالية
            if results:
                with self._webapp_lock:
                    self._webapp_results = results + self._webapp_results

    def _webapp_scan_worker(self, op):
        try:
            result = self.apply_webapp_op(op)
        except Exception:
            result = {"request_id": str(op.get("request_id", "")),
                      "ok": False, "undoable": False,
                      "message": "تعذرت قراءة البطاقة، أعد المحاولة."}
        with self._webapp_lock:
            self._webapp_results.append(result)

    def start(self):
        """بدء واحد فقط: خيط استطلاع واحد ونسخة بوت واحدة.
        إن كانت نسخة أخرى تعمل (تداخل إعادة تشغيل التحديث)
        ننتظر ونعيد المحاولة حتى تخرج، فلا بوتان ولا بوت ميت."""
        with self._start_lock:
            if self.running and self._poll_thread is not None \
                    and self._poll_thread.is_alive():
                return True
            if not self._acquire_instance_lock():
                self.bot_blocked = True
                if self._lock_retry_thread is None or \
                        not self._lock_retry_thread.is_alive():
                    self._lock_retry_thread = threading.Thread(
                        target=self._lock_retry, daemon=True)
                    self._lock_retry_thread.start()
                return False
            self.bot_blocked = False
            self._generation += 1
            generation = self._generation
            self.running = True
            if self.settings.get("buttons_version") != EDITION2_VERSION:
                self.settings["buttons_version"] = EDITION2_VERSION
                self.save_settings()
                threading.Thread(target=self.push_buttons_silent,
                                 daemon=True).start()
            threading.Thread(target=self.notify_existing_no_shift,
                             daemon=True).start()
            threading.Thread(target=self._absent_alert_loop,
                             args=(generation,), daemon=True).start()
            self._poll_thread = threading.Thread(
                target=self._poll, args=(generation,), daemon=True)
            self._poll_thread.start()
            return True

    def _lock_retry(self):
        while self.bot_blocked:
            threading.Event().wait(3)
            if self.start():
                return

    def stop(self):
        with self._start_lock:
            self.running = False
            self.bot_blocked = False
            self._generation += 1  # الخيوط القديمة تبطل فوراً
            self._release_instance_lock()

    def _poll(self, generation=None):
        # offset محلي يتقدم فور وضع الرسالة في الطابور، فلا يعيد
        # الاستطلاع جلبها قبل تأكيد معالجتها (سبب «كل شي دبل»
        # في 2.89). offset المحفوظ لا يتقدم إلا بعد المعالجة،
        # فإعادة التشغيل بين الجلب والمعالجة تعيدها ولا تضيع.
        local_offset = int(self.settings.get("offset", 0) or 0)
        while self.running and (generation is None
                                or generation == self._generation):
            try:
                fetch_offset = max(
                    local_offset,
                    int(self.settings.get("offset", 0) or 0))
                result = self.api("getUpdates", {
                    "offset": fetch_offset,
                    "timeout": 25}, timeout=35)
                for update in result.get("result", []):
                    if not self.running or (generation is not None
                                            and generation
                                            != self._generation):
                        return  # خيط قديم: لا يضع شيئاً في الطابور
                    update_id = update.get("update_id")
                    if update_id:
                        local_offset = max(local_offset,
                                           int(update_id) + 1)
                    if not self.claim_update(update_id):
                        continue  # مكرر: عولج أو في الطابور أصلاً
                    callback = update.get("callback_query") or {}
                    if callback:
                        chat = ((callback.get("message") or {})
                                .get("chat") or {}).get("id")
                        if chat:
                            self.queue.put((
                                "cb", chat, callback.get("data", ""),
                                callback.get("id", ""),
                                (callback.get("message") or {}).get(
                                    "message_id"),
                                self._now().strftime("%H:%M"),
                                update_id))
                        else:
                            self.ack_offset(update_id)
                        continue
                    msg = update.get("message") or {}
                    photos = msg.get("photo") or []
                    stamp = msg.get("date") or 0
                    msg_dt = (datetime.datetime.fromtimestamp(stamp)
                              if stamp else self._now())
                    if photos:
                        chat = (msg.get("chat") or {}).get("id")
                        if chat:
                            self.queue.put((
                                "photo", chat,
                                photos[-1].get("file_id", ""),
                                msg_dt.strftime("%H:%M"),
                                msg_dt.date().isoformat(), update_id))
                        else:
                            self.ack_offset(update_id)
                        continue
                    text = (msg.get("text") or "").strip()
                    chat = (msg.get("chat") or {}).get("id")
                    if chat and text:
                        name = ((msg.get("from") or {}).get("first_name")
                                or "")
                        self.queue.put((chat, text, name,
                                        msg_dt.strftime("%H:%M"),
                                        msg_dt.date().isoformat(),
                                        update_id))
                    else:
                        self.ack_offset(update_id)
            except Exception as exc:
                # 409 = بوت آخر (التابلت) يستطلع بالتوكن نفسه
                now_ts = time.time()
                if now_ts - self._poll_error_at > 300:
                    self._poll_error_at = now_ts
                    try:
                        self.data.log(
                            "تعذر استطلاع تلقرام: %r" % (exc,),
                            source="البوت")
                    except Exception:
                        pass
                threading.Event().wait(3)

    # ---- منطق المحادثة (يُستدعى من الخيط الرئيسي فقط) ----
    def handle(self, chat_id, text, sender_name="", time_text="",
               msg_date=None):
        """كل تسجيل في فترة تاريخ الرسالة لا الفترة المعروضة."""
        date = msg_date or self._today()
        if isinstance(date, str):
            date = datetime.date.fromisoformat(date)
        prev_date = getattr(self._local, "date", None)
        prev_now = getattr(self._local, "now", None)
        self._local.date = date
        if time_text:
            try:
                hh, mm = time_text.split(":")[:2]
                self._local.now = datetime.datetime.combine(
                    date, datetime.time(int(hh), int(mm)))
            except Exception:
                pass
        try:
            self.data.apply_pending_shifts(
                now=getattr(self._local, "now", None)
                or datetime.datetime.combine(date, datetime.time(12)))
            with self.data.period_context(date):
                return self._handle_inner(chat_id, text, sender_name,
                                          time_text)
        except Exception:
            # خطأ/فشل حفظ: الحالة تُصفّى فلا تعلق الخطوة القديمة
            # وتخطف ضغطة القائمة الرئيسية التالية
            self.states.pop(chat_id, None)
            raise
        finally:
            self._local.date = prev_date
            self._local.now = prev_now

    def _handle_inner(self, chat_id, text, sender_name="", time_text=""):
        # الأرقام العربية ٠١٢٣ تُقرأ مثل 0123 في الكود وأرقام العمال
        text = text.translate(str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
        # زر اليوم بنقطته الملونة يعمل كضغط اليوم نفسه تماماً
        text = re.sub(r"^[🟢🔴🟡🔵⚪]\s+(\d+|اليوم)$", r"\1", text)
        if not time_text:
            time_text = self._now().strftime("%H:%M")
        if "القائمة الرئيسية" in text:
            text = "الرئيسية"
        if text.replace("✔", "").replace("✓", "").strip() == "انتهاء":
            text = "انتهاء"
        text = {"/list": "قائمة", "/summary": "ملخص",
                "📋 قائمة العمال": "قائمة", "📊 ملخص اليوم": "ملخص", "📋 تقارير المخالفات": "مخالفات", "📋 مخالفات": "مخالفات",
                "🏠 القائمة الرئيسية": "الرئيسية",
                "🔄 تحديث": "تحديث",
                "📝 تحضير جماعي ليوم": "جماعي",
                "✏️ تعديل تحضير عامل": "تعديل",
                "🔁 تغيير شفت عامل": "تغيير الشفت",
                "➕ إضافة عامل": "إضافة عامل",
                "🔴 خروج جماعي لليوم": "خروج جماعي",
                "🟢 دخول جماعي لليوم": "دخول جماعي",
                "❌ غياب جماعي": "غياب جماعي",
                "⏳ لم يُحضّروا اليوم": "لم يحضروا",
                "🚪 من لم يخرج": "من لم يخرج",
                "🟢 دخول": "دخول", "🔴 خروج": "خروج",
                "🟢 اعتماد دخول": "اعتماد دخول",
                "🔴 اعتماد خروج": "اعتماد خروج",
                "✖ إلغاء": "إلغاء",
                "✔ انتهاء": "انتهاء",
                "👑 المشرفون": "المشرفون",
                "👥 الأسماء": "الأسماء", "الأسماء 👥": "الأسماء",
                "تحضير+خروج بالأسماء": "الأسماء",
                "المزيد ⬇": "المزيد", "⬇ المزيد": "المزيد",
                "📥 طلبات معلقة": "طلبات معلقة",
                "↩ رجوع للمشرفين": "رجوع للمشرفين",
                "↩ رجوع للطلبات": "رجوع للطلبات",
                "✅ منح صلاحية التحضير الكامل":
                    "منح صلاحية التحضير الكامل",
                "🚫 سحب صلاحية التحضير الكامل":
                    "سحب صلاحية التحضير الكامل",
                "✅ منح صلاحية التحضير بالأسماء":
                    "منح صلاحية التحضير بالأسماء",
                "🚫 سحب صلاحية التحضير بالأسماء":
                    "سحب صلاحية التحضير بالأسماء",
                "✅ منح صلاحية صفحة الحضور":
                    "منح صلاحية صفحة الحضور",
                "🚫 سحب صلاحية صفحة الحضور":
                    "سحب صلاحية صفحة الحضور",
                "📱 صفحة الحضور": "صفحة الحضور",
                "🔌 إلغاء الربط": "إلغاء الربط",
                "✔ تأكيد إلغاء الربط": "تأكيد إلغاء الربط",
                "✅ موافقة": "موافقة",
                "❌ رفض": "رفض",
                "📅 اليوم": "اليوم",
                "🟢 حضّر دخوله الآن": "حضّر دخوله الآن"}.get(text, text)
        if text.startswith("📥 طلبات معلقة"):
            text = "طلبات معلقة"
        supervisors = self.settings.setdefault("supervisors", [])
        code = self.settings.get("code", "").strip()
        if self.is_manager(chat_id) and chat_id not in supervisors:
            supervisors.append(chat_id)
            self.settings.setdefault("names", {}).setdefault(
                str(chat_id), sender_name or "المدير")
            self.save_settings()
        if chat_id not in supervisors:
            pending = self.settings.setdefault("pending_supervisors", [])
            if code and text == code:
                if chat_id not in [p.get("chat_id") for p in pending]:
                    pending.append({"chat_id": chat_id,
                                    "name": sender_name or "مشرف",
                                    "date": datetime.datetime.now(
                                    ).strftime("%Y-%m-%d %H:%M")})
                    self.save_settings()
                    self.data.log("طلب ربط مشرف جديد: %s"
                                  % (sender_name or chat_id))
                self.send(chat_id,
                          "وصل طلبك. ربطك مشرفاً بانتظار موافقة المدير "
                          "من خانة المشرفين في البرنامج.")
            elif chat_id in [p.get("chat_id") for p in pending]:
                self.send(chat_id, "طلبك ما زال بانتظار موافقة المدير.")
            else:
                self.send(chat_id, "هذا بوت كشف الأجانب للمشرفين فقط.\n"
                                   "أرسل كود المشرفين للربط.")
            return
        state = self.states.get(chat_id)
        if state and state.get("step") == "enter_now":
            if text in ("🟢 حضّر دخوله الآن", "حضّر دخوله الآن"):
                punch_state = {"step": "punch", "kind": "in",
                               "count": 0}
                self.states[chat_id] = punch_state
                self._punch_number(chat_id, punch_state,
                                   state["number"], time_text)
                return
            if text in ("الرئيسية", "إلغاء", "انتهاء"):
                self.states.pop(chat_id, None)
                self.send(chat_id,
                          "لم يُسجل دخوله بعد. متى حضر حضّره من "
                          "«📱 صفحة الحضور» أو صوّر كرته.",
                          buttons=self.main_buttons(chat_id))
                return
            # أي رسالة أخرى تلغي حالة الزر وتكمل طريقها الطبيعي
            self.states.pop(chat_id, None)
            state = None
        if state and state.get("step") in (
                "noon_return", "noon_exit_time") and text in (
                "خروج جماعي", "خروج"):
            # زر الخروج أثناء سؤال «خرج ظهراً وعاد» لا يُبتلع:
            # يلغي السؤال ويكمل لمسار الخروج فيسجل خروجاً فقط
            # بوقته الفعلي ولا دخولاً ثانياً من عنده (حالة 1004)
            self.states.pop(chat_id, None)
            state = None
        if state and state.get("step") in (
                "noon_return", "noon_exit_time"):
            number = state["queue"][0]
            idx = number - NUMBER_BASE
            with self.data.period_context(self._today()):
                emp = self.data.employees[idx]
                emp_name = emp["name"]
            if text in ("بقي داخلاً", "الرئيسية", "إلغاء",
                        "انتهاء"):
                in1 = state.get("in1", "")
                self.data.log(
                    "بقي داخلاً رقم %d — %s — يوم %d: داخل منذ "
                    "%s بلا خروج ظهر، وحسم المشرف أنه بقي داخلاً"
                    % (number, emp_name, self._today().day, in1),
                    "البوت — %s" % self.settings.get(
                        "names", {}).get(str(chat_id), "مشرف"))
                self.send(chat_id,
                          "بقي %d — %s داخلاً منذ %s كما هو، ولم "
                          "يُسجل له خروج ظهر ولا دخول عصرية."
                          % (number, emp_name, in1),
                          buttons=self.main_buttons(chat_id))
                self._noon_next(chat_id, state)
                return
            if state["step"] == "noon_return" and \
                    text == "خرج ظهراً وعاد":
                state = dict(state, step="noon_exit_time")
                self.states[chat_id] = state
                self.send(chat_id,
                          "%d — %s: متى خرج ظهراً؟ اضغط «12:00 "
                          "ظهراً» أو اكتب الوقت ساعة:دقائق، ثم "
                          "يُسجل دخوله العصرية بوقت رسالتك %s."
                          % (number, emp_name,
                             state["entry_time"]),
                          buttons=[[("12:00 ظهراً", "noon12")],
                                   [("✖ إلغاء", "cancel")]])
                return
            if state["step"] == "noon_exit_time":
                exit_time = ("12:00" if text == "12:00 ظهراً"
                             else parse_clock_time(text))
                if not exit_time:
                    self.send(chat_id,
                              "⚠️ الوقت غير صحيح. اكتب وقت خروج "
                              "الظهر ساعة:دقائق أو اضغط «12:00 "
                              "ظهراً»:",
                              buttons=[[("12:00 ظهراً", "noon12")],
                                       [("✖ إلغاء", "cancel")]])
                    return
                self._noon_apply(chat_id, state, exit_time)
                return
            self.send(chat_id,
                      "اختر: «خرج ظهراً وعاد» أو «بقي داخلاً».",
                      buttons=[[("خرج ظهراً وعاد", "noon_return")],
                               [("بقي داخلاً", "noon_stay")]])
            return
        if state and state.get("step") in (
                "punch", "bulk_exit", "bulk_kind", "bulk_numbers") \
                and text in ("دوام اليوم الاستثنائي", "دخول جماعي",
                             "خروج جماعي", "غياب جماعي", "تعديل",
                             "الأسماء", "المزيد", "الرئيسية",
                             "لم يحضروا", "من لم يخرج", "ملخص",
                             "إضافة عامل", "تغيير الشفت", "جماعي"):
            # زر قائمة أثناء الدخول/الخروج لا يُبتلع كرقم عامل
            self.states.pop(chat_id, None)
            state = None
        if state and str(state.get("step", "")).startswith("today_"):
            if text in ("الرئيسية", "إلغاء", "انتهاء"):
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي دوام اليوم، لم يُسجل شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            if state["step"] == "today_number":
                # من زر «دوام اليوم الاستثنائي» في القائمة الرئيسية
                number = int(text) if text.isdigit() else 0
                idx = number - NUMBER_BASE
                emp = (self.data.employees[idx]
                       if 0 <= idx < len(self.data.employees)
                       else None)
                if emp is None or not emp.get("name", "").strip():
                    self.send(
                        chat_id,
                        "لا يوجد عامل بهذا الرقم. أرسل رقم العامل "
                        "الصحيح لدوام اليوم الاستثنائي:",
                        buttons=[[("🏠 القائمة الرئيسية", "home")]])
                    return
                self._start_today(chat_id, idx, number,
                                  self._today().day)
                return
            if state["step"] == "today_pick":
                if text == "شفت واحد اليوم":
                    self._apply_day_schedule(chat_id, state, "one")
                    return
                if text == "شفتان اليوم":
                    self._apply_day_schedule(chat_id, state, "two")
                    return
                if text == "🌙 عمل ليلاً":
                    self.states[chat_id] = dict(
                        state, step="night_pick")
                    self.send(
                        chat_id,
                        "🌙 %d — %s — يوم %d عمل ليلاً، متى انتهى "
                        "فجراً؟\nسيرتاح 12 ساعة ويداوم عصراً بنفس "
                        "الرقم، وشفته الأصلي لا يتغير لباقي الأيام."
                        % (state["number"], state["name"],
                           state["day"]),
                        buttons=self.night_buttons())
                    return
                if text == "وقت يدوي":
                    self.states[chat_id] = dict(
                        state, step="today_manual_start")
                    self.send(
                        chat_id,
                        self._manual_start_prompt(state["number"],
                                                  state["name"]),
                        buttons=[[("✖ إلغاء", "cancel")]])
                    return
                if text == "إلغاء دوام اليوم":
                    self._apply_cancel_today(chat_id, state)
                    return
                emp = self.data.employees[state["idx"]]
                self.send(chat_id,
                          "اختر دوام اليوم من الكيبورد:",
                          buttons=self._today_buttons(
                              emp, state["day"]))
                return
            if state["step"] == "today_manual_start":
                start = parse_day_time(text)
                if not start:
                    self.send(
                        chat_id,
                        "⚠️ الوقت غير صحيح، لم يُسجل شيء.\n"
                        + self._manual_start_prompt(
                            state["number"], state["name"]),
                        buttons=[[("✖ إلغاء", "cancel")]])
                    return
                self.states[chat_id] = dict(
                    state, step="today_manual_end", start=start)
                self.send(
                    chat_id,
                    self._manual_end_prompt(state["number"],
                                            state["name"], start),
                    buttons=[[("✖ إلغاء", "cancel")]])
                return
            if state["step"] == "today_manual_end":
                end = parse_day_time(text, allow_24=True)
                if not end or _time_min(end) <= _time_min(
                        state["start"]):
                    self.send(
                        chat_id,
                        "⚠️ نهاية الدوام غير صحيحة أو ليست بعد "
                        "البداية %s، لم يُسجل شيء.\n"
                        % arabic_clock(state["start"])
                        + self._manual_end_prompt(
                            state["number"], state["name"],
                            state["start"]),
                        buttons=[[("✖ إلغاء", "cancel")]])
                    return
                self._apply_day_schedule(
                    chat_id, state, "manual",
                    start=state["start"], end=end)
                return
        if state and state.get("step") in ("night_pick", "night_time"):
            if text in ("الرئيسية", "إلغاء", "انتهاء"):
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي تسجيل العمل الليلي، "
                                   "لم يُسجل شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            if state["step"] == "night_pick":
                if text in self.NIGHT_QUICK:
                    self._apply_night(
                        chat_id, state["idx"], state["number"],
                        state["name"], state["day"],
                        self.NIGHT_QUICK[text])
                    return
                if text == "وقت آخر":
                    state = dict(state, step="night_time")
                    self.states[chat_id] = state
                    self.send(chat_id,
                              "🌙 %d — %s: اكتب وقت انتهاء عمله "
                              "الليلي فجراً بالساعة والدقائق، مثل "
                              "6:30 أو ٦:٣٠ أو 6:30 صباحاً:"
                              % (state["number"], state["name"]),
                              buttons=[[("✖ إلغاء", "cancel")]])
                    return
                self.send(chat_id,
                          "متى انتهى عمله الليلي فجراً؟ اختر:",
                          buttons=self.night_buttons())
                return
            # night_time: وقت يدوي بصيغتي 24/12 ساعة
            end = parse_night_end(text)
            if not end:
                self.send(chat_id,
                          "⚠️ الوقت غير صحيح، لم يُسجل شيء. اكتب وقت "
                          "انتهاء العمل الليلي فجراً بالساعة والدقائق، "
                          "مثل 6:30 أو ٦:٣٠ أو 6:30 صباحاً:",
                          buttons=[[("✖ إلغاء", "cancel")]])
                return
            if state.get("absent_key"):
                # من إشعار لم يحضر: يُعالج فيختفي من عند الكل
                self._mark_absent_handled(
                    dict(state, handled_by=self.sup_name(chat_id)),
                    "عمل ليلاً: %s" % night_exception_text(
                        {"end": end, "start": night_start_for(end)}))
            self._apply_night(chat_id, state["idx"], state["number"],
                              state["name"], state["day"], end)
            return
        if state and str(state.get("step", "")).startswith("forgot_"):
            if text in ("الرئيسية", "إلغاء", "انتهاء"):
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي تصحيح «نسيت تحضيره»، "
                                   "لم يُسجل شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            if state["step"] == "forgot_day":
                days = period_days(self.data.year, self.data.month)
                if text == "اليوم":
                    day = self._today().day
                elif text.isdigit() and int(text) in days:
                    day = int(text)
                else:
                    self.send(chat_id, "اختر اليوم من الكيبورد:",
                              buttons=self.day_buttons(
                                  self.data.employees[state["idx"]]))
                    return
                self._start_forgot(chat_id, state["idx"],
                                   state["number"], day)
                return
            if state["step"] == "forgot_kind":
                kind = {"دخول": "in", "خروج": "out"}.get(text)
                if not kind:
                    self.send(chat_id,
                              "المنسي دخول أم خروج؟ اختر:",
                              buttons=[[("🟢 دخول", "forgot_in"),
                                        ("🔴 خروج", "forgot_out")],
                                       [("✖ إلغاء", "cancel")]])
                    return
                state = dict(state, step="forgot_time", kind=kind)
                self.states[chat_id] = state
                self.send(chat_id,
                          "🕐 %d — %s — يوم %d: ما وقت %s الفعلي؟ "
                          "اكتبه بالساعة والدقائق، مثل 9:05 أو "
                          "٩:٠٥ أو 18:10 أو 6:10 مغرباً:"
                          % (state["number"], state["name"],
                             state["day"],
                             "الدخول" if kind == "in" else "الخروج"),
                          buttons=[[("✖ إلغاء", "cancel")]])
                return
            if state["step"] == "forgot_time":
                actual = parse_clock_time(text)
                if not actual:
                    self.send(chat_id,
                              "⚠️ الوقت غير صحيح، لم يُسجل شيء. "
                              "اكتب الوقت الفعلي بالساعة والدقائق، "
                              "مثل 9:05 أو ٩:٠٥ أو 18:10 أو 6:10 مغرباً:",
                              buttons=[[("✖ إلغاء", "cancel")]])
                    return
                effective = period_date(self.data.year,
                                        self.data.month,
                                        state["day"])
                actual_min = (int(actual[:2]) * 60
                              + int(actual[3:5]))
                now_min = (int(time_text[:2]) * 60
                           + int(time_text[3:5]))
                if effective > self._today() or (
                        effective == self._today()
                        and actual_min > now_min):
                    self.send(chat_id,
                              "⚠️ الوقت الفعلي في المستقبل، لم "
                              "يُسجل شيء. اكتب الوقت الذي حدث فيه "
                              "فعلاً بالساعة والدقائق:",
                              buttons=[[("✖ إلغاء", "cancel")]])
                    return
                _target, blocker = self.data._correction_plan(
                    state["idx"], state["kind"], state["day"],
                    actual)
                if blocker:
                    self.states.pop(chat_id, None)
                    self.send(chat_id, "⚠️ %s" % blocker,
                              buttons=self.main_buttons(chat_id))
                    return
                state = dict(state, step="forgot_reason",
                             actual=actual)
                self.states[chat_id] = state
                self.send(chat_id,
                          "🕐 %s %d — %s يوم %d الساعة %s، ما السبب؟"
                          % ("دخول" if state["kind"] == "in"
                             else "خروج", state["number"],
                             state["name"], state["day"],
                             arabic_clock(actual)),
                          buttons=[[("نسيان المشرف", "r1"),
                                    ("انشغال", "r2")],
                                   [("سبب آخر", "r3")],
                                   [("✖ إلغاء", "cancel")]])
                return
            if state["step"] == "forgot_reason":
                if text == "سبب آخر":
                    state = dict(state, step="forgot_reason_text")
                    self.states[chat_id] = state
                    self.send(chat_id, "اكتب سبب نسيان التحضير:",
                              buttons=[[("✖ إلغاء", "cancel")]])
                    return
                if text in self.FORGOT_REASONS[:2]:
                    self._apply_forgot(chat_id, state, text,
                                       time_text)
                    return
                self.send(chat_id, "اختر السبب:",
                          buttons=[[("نسيان المشرف", "r1"),
                                    ("انشغال", "r2")],
                                   [("سبب آخر", "r3")],
                                   [("✖ إلغاء", "cancel")]])
                return
            if state["step"] == "forgot_reason_text":
                if not text.strip():
                    self.send(chat_id, "اكتب سبب نسيان التحضير:",
                              buttons=[[("✖ إلغاء", "cancel")]])
                    return
                self._apply_forgot(chat_id, state, text.strip(),
                                   time_text)
                return
        if text == "الرئيسية" and not (
                state and state.get("step") == "bulk_absent_pick"):
            self.states.pop(chat_id, None)
            self.send(chat_id, "القائمة الرئيسية:",
                      buttons=self.main_buttons(chat_id))
            return
        if text == "انتهاء" and not (
                state and state.get("step") in
                ("punch", "bulk_exit", "bulk_numbers", "bulk_kind",
                 "bulk_absent_pick")):
            count = state.get("count", 0) if state else 0
            self.states.pop(chat_id, None)
            self.send(chat_id,
                      "انتهى: %d عاملاً ✓" % count if count else "انتهى ✓",
                      buttons=self.main_buttons(chat_id))
            return
        if text == "المزيد":
            self._page_redirect(chat_id, "قائمة «المزيد»")
            return
        admin_texts = ("المشرفون", "طلبات معلقة", "رجوع للمشرفين",
                       "رجوع للطلبات", "منح صلاحية التحضير الكامل",
                       "سحب صلاحية التحضير الكامل",
                       "منح صلاحية التحضير بالأسماء",
                       "سحب صلاحية التحضير بالأسماء",
                       "منح صلاحية صفحة الحضور",
                       "سحب صلاحية صفحة الحضور", "إلغاء الربط",
                       "تأكيد إلغاء الربط", "موافقة", "رفض")
        in_admin = bool(state) and str(
            state.get("step", "")).startswith("admin_")
        if text in admin_texts or in_admin:
            if not self.is_manager(chat_id):
                self.states.pop(chat_id, None)
                self.send(chat_id, "هذه الإدارة للمدير فقط.",
                          buttons=self.main_buttons(chat_id))
                return
            if self.handle_admin(chat_id, text, state):
                return
            if text in ("المشرفون", "رجوع للمشرفين"):
                self.admin_supervisors(chat_id)
            elif text in ("طلبات معلقة", "رجوع للطلبات"):
                self.admin_pending(chat_id)
            else:
                self.send(chat_id,
                          "افتح «👑 المشرفون» أو «📥 طلبات معلقة» أولاً.",
                          buttons=self.main_buttons(chat_id))
            return
        if text == "صفحة الحضور":
            if not self.has_webapp(chat_id):
                self.send(chat_id,
                          "صفحة الحضور بصلاحية المدير فقط، "
                          "وليست ممنوحة لك.",
                          buttons=self.main_buttons(chat_id))
                return
            self.send_inline(
                chat_id,
                "اضغط الزر التالي لفتح صفحة الحضور داخل تلقرام:",
                [[("📱 فتح صفحة الحضور", "webapp:open")]])
            return
        if text in ("الأسماء", "تحضير بالأسماء", "خروج بالأسماء",
                    "غياب بالأسماء"):
            self._page_redirect(
                chat_id, "التحضير والخروج والغياب بالأسماء")
            return
        if state and state.get("step") == "assign_shift":
            if self.shift_id_from_text(text):
                value = self.shift_id_from_text(text)
                current = self.data.shift_of(state["idx"])
                if current is not None:
                    by = self.data.shift_assigned_by(state["idx"])
                    self.states.pop(chat_id, None)
                    self.send(chat_id,
                              ("تم تعيين %s لهذا العامل من قبل "
                               "المشرف %s" % (
                                   self.data.shift_name(current), by)) if by else
                              ("تم تعيين %s لهذا العامل من قبل "
                               "مشرف آخر" % (
                                   self.data.shift_name(current))),
                              buttons=self.main_buttons(chat_id))
                    return
                supervisor = self.sup_name(chat_id)
                self.assign_shift(state["idx"], value, by=supervisor)
                self.data.log("اعتماد شفت رقم %d — %s: %s"
                              % (state["number"], state["name"], text),
                              source="البوت — %s" % supervisor)
                self.states.pop(chat_id, None)
                self.on_change()
                self.send(chat_id,
                          "حُفظ شفت رقم %d — %s: %s ✓"
                          % (state["number"], state["name"], text),
                          buttons=self.main_buttons(chat_id))
                return
            self.send(chat_id, "كم شفت هذا العامل؟ اختر:",
                      buttons=self.shift_choice_buttons())
            return
        if state and state.get("step") == "choose_shift":
            if "إلغاء" in text:
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي التسجيل.",
                          buttons=self.main_buttons(chat_id))
                return
            if self.shift_id_from_text(text):
                value = self.shift_id_from_text(text)
                if self.data.shift_of(state["idx"]) is None:
                    self.assign_shift(state["idx"], value,
                                      by=self.sup_name(chat_id))
                self.on_change()
                if state.get("kind") == "status":
                    emp = self.data.employees[state["idx"]]
                    self.states[chat_id] = {
                        "step": "pick_status", "emp": emp,
                        "number": state["number"],
                        "mode": state.get("mode", "")}
                    self.send(chat_id,
                              "رقم %d — %s (%s)\nاختر الحالة:"
                              % (state["number"], emp["name"],
                                 self.data.shift_label(state["idx"])),
                              buttons=self.status_buttons())
                    return
                punch_state = {"step": "punch", "kind": state["kind"],
                               "count": state.get("count", 0)}
                self.states[chat_id] = punch_state
                self._punch_number(chat_id, punch_state, state["number"],
                                   state["time_text"])
                return
            self.send(chat_id, "اختر شفت العامل:",
                      buttons=self.shift_choice_buttons() + [
                               [("✖ إلغاء", "cancel")]])
            return
        if state and state.get("step") == "photo_shift":
            if "إلغاء" in text:
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي تسجيل الكرت.",
                          buttons=self.main_buttons(chat_id))
                return
            if self.shift_id_from_text(text):
                value = self.shift_id_from_text(text)
                if self.data.shift_of(state["idx"]) is None:
                    self.assign_shift(state["idx"], value,
                                      by=self.sup_name(chat_id))
                self.on_change()
                self._photo_prompt(chat_id, state["number"],
                                   state["time_text"],
                                   state.get("pending", []))
                return
            self.send(chat_id, "اختر شفت العامل:",
                      buttons=self.shift_choice_buttons() + [
                               [("✖ إلغاء", "cancel")]])
            return
        if text in ("اعتماد دخول", "اعتماد خروج", "إلغاء") and state \
                and state.get("step") == "photo_confirm":
            pending = state.get("pending", [])
            if text == "إلغاء":
                self.send(chat_id, "أُلغي تسجيل الكرت %d."
                          % state["number"],
                          buttons=self.main_buttons(chat_id))
            else:
                kind = "in" if text == "اعتماد دخول" else "out"
                punch_state = {"step": "punch", "kind": kind, "count": 0}
                self.states[chat_id] = punch_state
                self._punch_number(chat_id, punch_state, state["number"],
                                   state.get("time_text", time_text))
            if pending:
                number, stamp = pending.pop(0)
                self._photo_prompt(chat_id, number, stamp, pending)
            return
        if text in ("دخول", "خروج"):
            kind = "in" if text == "دخول" else "out"
            self.states[chat_id] = {"step": "punch", "kind": kind,
                                    "count": 0}
            self.send(chat_id,
                      "%s اليوم: اكتب رقم العامل أو صوّر كرته، رقماً "
                      "ورا رقم أو كرتاً ورا كرت، ثم «✔ انتهاء»." % text,
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        if state and state.get("step") == "punch":
            if text == "انتهاء":
                count = state.get("count", 0)
                label = "الدخول" if state["kind"] == "in" else "الخروج"
                self.states.pop(chat_id, None)
                self.send(chat_id, "انتهى تسجيل %s: %d عاملاً ✓"
                          % (label, count), buttons=self.main_buttons(chat_id))
                return
            if text.isdigit():
                self._punch_number(chat_id, state, int(text), time_text)
                return
            self.send(chat_id, "اكتب رقم العامل أو صوّر كرته، أو "
                               "«✔ انتهاء».",
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        if state and state.get("step") == "exit_reason":
            queue = state.get("queue", [])
            idx, number, day = queue.pop(0)
            supervisor = self.settings.get("names", {}).get(
                str(chat_id), "مشرف")
            self.data.save_exit_reason(idx, day, text, supervisor)
            self.on_change()
            if queue:
                self.states[chat_id] = {"step": "exit_reason",
                                        "queue": queue,
                                        "back": state.get("back")}
                nidx, nnumber, nday = queue[0]
                self.send(chat_id,
                          "حُفظ السبب ✓\n%d — %s خرج قبل انتهاء دوامه، "
                          "ما السبب؟ اكتبه:"
                          % (nnumber,
                             self.data.employees[nidx].get("name", "")))
                return
            back = state.get("back")
            if back == "names":
                self.states.pop(chat_id, None)
                self.send(chat_id, "حُفظ السبب في ملف العامل ✓",
                          buttons=self.main_buttons(chat_id))
            elif back == "bulk_exit":
                self.states[chat_id] = {"step": "bulk_exit",
                                        "count": state.get("count", 0)}
                self.send(chat_id,
                          "حُفظ السبب في ملف العامل ✓ أرسل أرقاماً أخرى "
                          "أو «✔ انتهاء».",
                          buttons=[[("✔ انتهاء", "finish")]])
            elif back == "punch":
                self.states[chat_id] = {"step": "punch", "kind": "out",
                                        "count": state.get("count", 0)}
                self.send(chat_id,
                          "حُفظ السبب في ملف العامل ✓ التالي أو «✔ انتهاء».",
                          buttons=[[("✔ انتهاء", "finish")]])
            else:
                self.states.pop(chat_id, None)
                self.send(chat_id, "حُفظ السبب في ملف العامل ✓",
                          buttons=self.main_buttons(chat_id))
            return
        if state and state.get("step") == "bulk_exit":
            if text == "انتهاء":
                count = state.get("count", 0)
                self.states.pop(chat_id, None)
                self.send(chat_id,
                          "انتهى الخروج الجماعي لليوم: خرج %d عاملاً ✓"
                          % count, buttons=self.main_buttons(chat_id))
                return
            numbers = [int(n) for n in re.findall(r"\d{4}", text)]
            if numbers:
                supervisor = self.settings.get("names", {}).get(
                    str(chat_id), "مشرف")
                today = self._today()
                day = today.day
                outcome = self._bulk_punch(
                    numbers, "out", day, time_text, supervisor)
                if outcome is None:
                    self.send(chat_id,
                              "⚠️ لم يُحفظ الخروج الجماعي، أعد "
                              "الإرسال. لم يُسجل شيء.",
                              buttons=[[("✔ انتهاء", "finish")]])
                    return
                done, skipped, early = outcome
                state["count"] = state.get("count", 0) + len(done)
                self.on_change()
                lines = []
                if done:
                    lines.append("🔴 خرج يوم %d (%d/%d) الساعة %s:\n%s"
                                 % (day, today.month, today.year,
                                    time_text, "\n".join(done)))
                if skipped:
                    lines.append("⚠️ لم يُسجل:\n%s" % "\n".join(skipped))
                lines.append("المجموع %d." % state.get("count", 0))
                if early:
                    self.states[chat_id] = {
                        "step": "exit_reason", "queue": early,
                        "back": "bulk_exit",
                        "count": state.get("count", 0)}
                    idx, number, eday = early[0]
                    lines.append(
                        "%d — %s خرج قبل انتهاء دوامه، ما السبب؟ "
                        "اكتبه وسيُحفظ في ملف العامل:"
                        % (number,
                           self.data.employees[idx].get("name", "")))
                    self.send(chat_id, "\n".join(lines))
                    return
                lines.append("أرسل أرقاماً أخرى أو «✔ انتهاء».")
                self.send(chat_id, "\n".join(lines),
                          buttons=[[("✔ انتهاء", "finish")]])
                return
            self.send(chat_id, "أرسل أرقام العمال، أو «✔ انتهاء».",
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        if text == "إضافة عامل":
            self.states[chat_id] = {"step": "add_worker_name"}
            self.send(chat_id, "إضافة عامل جديد: أرسل اسم العامل كاملاً.",
                      buttons=[[("🏠 القائمة الرئيسية", "home")]])
            return
        if state and state.get("step") == "add_worker_name":
            name = text.strip()
            if len(name) < 3 or name.isdigit():
                self.send(chat_id, "أرسل اسم العامل كاملاً بالحروف.",
                          buttons=[[("🏠 القائمة الرئيسية", "home")]])
                return
            if any(e.get("name", "").strip() == name
                   for e in self.data.employees):
                self.states.pop(chat_id, None)
                self.send(chat_id,
                          "⚠️ يوجد عامل بنفس الاسم في الكشف، لم يُضف.",
                          buttons=self.main_buttons(chat_id))
                return
            idx = self.data.first_empty()
            if idx is None:
                self.states.pop(chat_id, None)
                self.send(chat_id, "الكشف ممتلئ، لا رقم فارغ.",
                          buttons=self.main_buttons(chat_id))
                return
            self.states[chat_id] = {"step": "add_worker_shift",
                                    "idx": idx, "name": name}
            self.send(chat_id,
                      "%s\nسيأخذ رقم %d. كم شفته؟"
                      % (name, emp_number(idx)),
                      buttons=self.shift_choice_buttons() + [
                               [("✖ إلغاء", "cancel")]])
            return
        if state and state.get("step") == "add_worker_shift":
            if "إلغاء" in text:
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغيت إضافة العامل.",
                          buttons=self.main_buttons(chat_id))
                return
            if self.shift_id_from_text(text):
                idx, name = state["idx"], state["name"]
                if self.data.employees[idx].get("name", "").strip():
                    idx = self.data.first_empty()
                if idx is None:
                    self.states.pop(chat_id, None)
                    self.send(chat_id, "الكشف ممتلئ، لا رقم فارغ.",
                              buttons=self.main_buttons(chat_id))
                    return
                self.data.clear_shift(idx)
                self.data.employees[idx] = {
                    "name": name, "off": "", "section": "", "days": {},
                    "times": {}, "punches": {}, "marked_by": {},
                    "corrections": {}, "night_exceptions": {},
                    "day_schedules": {}}
                self.data.save()
                self.data.propagate_worker_forward(name, idx)
                supervisor = self.sup_name(chat_id)
                self.assign_shift(idx, self.shift_id_from_text(text),
                                  by=supervisor)
                self.data.log("إضافة عامل رقم %d — %s — %s"
                              % (emp_number(idx), name, text),
                              source="البوت — %s" % supervisor)
                self.states.pop(chat_id, None)
                self.on_change()
                self.send(chat_id,
                          "أُضيف: رقم %d — %s — %s ✓"
                          % (emp_number(idx), name, text),
                          buttons=self.main_buttons(chat_id))
                return
            self.send(chat_id, "اختر شفت العامل الجديد:",
                      buttons=self.shift_choice_buttons() + [
                               [("✖ إلغاء", "cancel")]])
            return
        if text == "تغيير الشفت":
            self.states[chat_id] = {"step": "change_shift_number"}
            self.send(chat_id,
                      "تغيير شفت عامل: أرسل رقم العامل.",
                      buttons=[[("🏠 القائمة الرئيسية", "home")]])
            return
        if state and state.get("step") == "change_shift_number":
            if text.isdigit():
                number = int(text)
                for i, emp in enumerate(self.data.employees):
                    if emp_number(i) == number and emp.get(
                            "name", "").strip():
                        self.states[chat_id] = {
                            "step": "change_shift_pick", "idx": i,
                            "number": number, "name": emp["name"]}
                        self.send(
                            chat_id,
                            "%d — %s\nشفته الحالي: %s\nاختر شفته الجديد:"
                            % (number, emp["name"],
                               self.data.shift_label(i)),
                            buttons=self.shift_choice_buttons() + [
                                     [("✖ إلغاء", "cancel")]])
                        return
            self.send(chat_id, "لا يوجد عامل بهذا الرقم. أرسل رقماً صحيحاً.",
                      buttons=[[("🏠 القائمة الرئيسية", "home")]])
            return
        if state and state.get("step") == "change_shift_pick":
            if "إلغاء" in text:
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي تغيير الشفت.",
                          buttons=self.main_buttons(chat_id))
                return
            if self.shift_id_from_text(text):
                value = self.shift_id_from_text(text)
                current = self.data.shift_of(state["idx"])
                if current is None:
                    # أول تعيين لعامل بلا شفت: فوري كما كان
                    supervisor = self.sup_name(chat_id)
                    self.assign_shift(state["idx"], value,
                                      by=supervisor)
                    self.data.log(
                        "تغيير شفت رقم %d — %s إلى %s"
                        % (state["number"], state["name"], text),
                        source="البوت — %s" % supervisor)
                    self.states.pop(chat_id, None)
                    self.on_change()
                    self.send(chat_id,
                              "حُفظ: رقم %d — %s صار %s ✓"
                              % (state["number"], state["name"], text),
                              buttons=self.main_buttons(chat_id))
                    return
                state["step"] = "change_shift_when"
                state["value"] = value
                note = self.data.pending_shift_note(state["idx"])
                self.send(
                    chat_id,
                    "%d — %s\nشفته الحالي: %s%s\nيصير %s من اليوم "
                    "أم من بكرة؟"
                    % (state["number"], state["name"],
                       self.data.shift_label(state["idx"]),
                       ("\n" + note) if note else "", text),
                    buttons=[[("من اليوم", "shift_today"),
                              ("من بكرة", "shift_tomorrow")],
                             [("✖ إلغاء", "cancel")]])
                return
            self.send(chat_id, "اختر شفت العامل الجديد:",
                      buttons=self.shift_choice_buttons() + [
                               [("✖ إلغاء", "cancel")]])
            return
        if state and state.get("step") == "change_shift_when":
            if "إلغاء" in text:
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي تغيير الشفت.",
                          buttons=self.main_buttons(chat_id))
                return
            if text in ("من اليوم", "من بكرة"):
                value = state["value"]
                label = self.data.shift_name(value)
                supervisor = self.sup_name(chat_id)
                if text == "من اليوم":
                    self.assign_shift(state["idx"], value,
                                      by=supervisor)
                    self.data.log(
                        "تغيير شفت رقم %d — %s إلى %s من اليوم"
                        % (state["number"], state["name"], label),
                        source="البوت — %s" % supervisor)
                    reply = ("حُفظ: رقم %d — %s صار %s من اليوم ✓"
                             % (state["number"], state["name"], label))
                else:
                    eff = self._today() + datetime.timedelta(days=1)
                    self.data.set_pending_shift(
                        state["idx"], value,
                        by="البوت — %s" % supervisor, effective=eff)
                    self.data.log(
                        "تغيير شفت رقم %d — %s إلى %s يسري من بكرة "
                        "%d/%d، واليوم على شفته القديم"
                        % (state["number"], state["name"], label,
                           eff.day, eff.month),
                        source="البوت — %s" % supervisor)
                    reply = ("حُفظ: رقم %d — %s يصير %s من بكرة "
                             "%d/%d ✓\nاليوم يبقى على شفته القديم: %s"
                             % (state["number"], state["name"], label,
                                eff.day, eff.month,
                                self.data.shift_label(state["idx"])))
                self.states.pop(chat_id, None)
                self.on_change()
                self.send(chat_id, reply,
                          buttons=self.main_buttons(chat_id))
                return
            self.send(chat_id, "من اليوم أم من بكرة؟",
                      buttons=[[("من اليوم", "shift_today"),
                                ("من بكرة", "shift_tomorrow")],
                               [("✖ إلغاء", "cancel")]])
            return
        if text == "دوام اليوم الاستثنائي":
            self.states[chat_id] = {"step": "today_number"}
            self.send(chat_id,
                      "دوام اليوم الاستثنائي: أرسل رقم العامل.",
                      buttons=[[("🏠 القائمة الرئيسية", "home")]])
            return
        if text == "تعديل":
            self.states[chat_id] = {"step": "edit_number"}
            self.send(chat_id, "تعديل تحضير: أرسل رقم العامل الذي أخطأت "
                               "في تحضيره.",
                      buttons=[[("🏠 القائمة الرئيسية", "home")]])
            return
        if state and state.get("step") == "edit_number":
            if text.isdigit():
                number = int(text)
                for i, emp in enumerate(self.data.employees):
                    if emp_number(i) == number and emp.get(
                            "name", "").strip():
                        self.states[chat_id] = {
                            "step": "edit_day", "emp": emp, "idx": i,
                            "number": number}
                        self.send(chat_id,
                                  "رقم %d — %s\nاختر اليوم المراد تعديله:"
                                  % (number, emp["name"]),
                                  buttons=self.day_buttons(emp))
                        return
            self.send(chat_id, "لا يوجد عامل بهذا الرقم. أرسل رقماً صحيحاً.",
                      buttons=[[("🏠 القائمة الرئيسية", "home")]])
            return
        if state and state.get("step") == "edit_day":
            days = period_days(self.data.year, self.data.month)
            if text == "اليوم":
                day = self._today().day
            elif text.isdigit() and int(text) in days:
                day = int(text)
            else:
                self.send(chat_id, "اختر اليوم من الكيبورد:",
                          buttons=self.day_buttons(state["emp"]))
                return
            emp = state["emp"]
            old = emp.get("days", {}).get(str(day), "") or "غير محضّر"
            punches = emp.get("punches", {}).get(str(day), {})
            clock = ""
            if punches.get("in1") or punches.get("in2"):
                parts = []
                if punches.get("in1"):
                    parts.append("دخول "
                                 + arabic_clock(punches["in1"]))
                if punches.get("out1"):
                    parts.append("خروج "
                                 + arabic_clock(punches["out1"]))
                if punches.get("in2"):
                    parts.append("دخول الشفت الثاني "
                                 + arabic_clock(punches["in2"]))
                if punches.get("out2"):
                    parts.append("خروجه "
                                 + arabic_clock(punches["out2"]))
                clock = " و".join(parts)
            elif emp.get("times", {}).get(str(day), ""):
                clock = ("حُضّر الساعة "
                         + arabic_clock(emp["times"][str(day)]))
            self.states[chat_id] = {"step": "edit_status", "emp": emp,
                                    "idx": state.get(
                                        "idx", state["number"]
                                        - NUMBER_BASE),
                                    "number": state["number"], "day": day,
                                    "old": old}
            today_note_text = today_exception_text(emp, day)
            night_note = ("\n" + today_note_text
                          if today_note_text else "")
            self.send(chat_id,
                      "رقم %d — %s — يوم %d: الحالي «%s»%s%s\n"
                      "اختر الحالة الصحيحة:"
                      % (state["number"], emp["name"], day, old,
                         " — " + clock if clock else "", night_note),
                      buttons=self.status_buttons(edit=True, emp=emp,
                                                  day=day))
            return
        if state and state.get("step") == "absent_pick":
            emp = self.data.employees[state["idx"]]
            if text in ("تراجع", "الرئيسية"):
                self.states.pop(chat_id, None)
                self.send(chat_id,
                          "تراجعت، لم يُغيَّب شيء. رقم %d — %s "
                          "كما هو." % (state["number"], emp["name"]),
                          buttons=self.main_buttons(chat_id))
                return
            which = state.get("labels", {}).get(text)
            if which is None:
                rows = [[("غياب " + o["text"], "absent_shift")]
                        for o in state["options"]]
                rows.append([("تراجع", "absent_back")])
                self.send(chat_id,
                          "اختر من الأزرار: غياب الشفت الصباحي "
                          "أم المسائي، بوقته:", buttons=rows)
                return
            supervisor = self.sup_name(chat_id)
            try:
                result = self.data.edit_shift_absence(
                    state["idx"], state["day"], which,
                    source="البوت — %s" % supervisor,
                    time_text=time_text, date=self._today())
            except SaveError:
                self.states.pop(chat_id, None)
                self.send(chat_id,
                          "⚠️ لم يُحفظ الغياب، أعد المحاولة. "
                          "لم يُسجل شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            self.states.pop(chat_id, None)
            self.on_change()
            self.send(chat_id, result["text"] + " ✓",
                      buttons=self.main_buttons(chat_id))
            return
        if state and state.get("step") in (
                "cancel_pick", "cancel_confirm"):
            emp, day = state["emp"], state["day"]
            supervisor = self.settings.get("names", {}).get(
                str(chat_id), "مشرف")
            if text == "تراجع" or text == "الرئيسية":
                self.states[chat_id] = dict(state, step="edit_status")
                self.send(chat_id,
                          "تراجعت، لم يُلغَ شيء. رقم %d — %s — "
                          "يوم %d كما هو. اختر الحالة الصحيحة:"
                          % (state["number"], emp["name"], day),
                          buttons=self.status_buttons(
                              edit=True, emp=emp, day=day))
                return
            if state["step"] == "cancel_pick" and \
                    text == "إلغاء اليوم كاملاً":
                detail = "، ".join(o["text"]
                                    for o in state["options"])
                self.states[chat_id] = dict(state,
                                            step="cancel_confirm")
                self.send(chat_id,
                          "تأكيد أخير: إلغاء تحضير اليوم كاملاً "
                          "لرقم %d — %s — يوم %d؟\n%s\n"
                          "سيصير اليوم فارغاً كله."
                          % (state["number"], emp["name"], day,
                             detail),
                          buttons=[[("✔ تأكيد إلغاء اليوم كاملاً",
                                     "cancel_all_yes")],
                                   [("تراجع", "cancel_back")]])
                return
            which = None
            if state["step"] == "cancel_confirm" and \
                    text == "✔ تأكيد إلغاء اليوم كاملاً":
                which = "all"
            elif state["step"] == "cancel_pick":
                which = state.get("labels", {}).get(text)
            if which is None:
                rows = [[("إلغاء " + o["text"], "cancel_shift")]
                        for o in state["options"]]
                if state["step"] == "cancel_pick":
                    rows.append([("إلغاء اليوم كاملاً",
                                  "cancel_all")])
                else:
                    rows = [[("✔ تأكيد إلغاء اليوم كاملاً",
                              "cancel_all_yes")]]
                rows.append([("تراجع", "cancel_back")])
                self.send(chat_id,
                          "اختر من الأزرار: إلغاء تحضير الصباح "
                          "أم الظهر أم العصرية، بوقته:",
                          buttons=rows)
                return
            try:
                result = self.data.cancel_attendance_verified(
                    state["idx"], day, which,
                    source="البوت — %s" % supervisor,
                    date=self._today())
            except SaveError:
                self.states.pop(chat_id, None)
                self.send(chat_id,
                          "⚠️ لم يُحفظ الإلغاء، أعد المحاولة. "
                          "لم يُلغَ شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            self.states.pop(chat_id, None)
            if not result["ok"]:
                self.send(chat_id, "⚠️ " + result["reason"] + ".",
                          buttons=self.main_buttons(chat_id))
                return
            self.on_change()
            self.send(chat_id, result["text"] + " ✓",
                      buttons=self.main_buttons(chat_id))
            return
        if state and state.get("step") == "edit_status":

            if text in VIOLATION_BUTTONS:
                kind = VIOLATION_BUTTONS[text]
                self.states[chat_id] = {
                    "step": "violation_note", "kind": kind,
                    "idx": state["idx"], "number": state["number"],
                    "name": state["emp"]["name"], "day": state["day"],
                    "amount": None}
                self.send(chat_id,
                          "%s رقم %d — %s — يوم %d:\nاكتب ملاحظة "
                          "%s (السبب) — إلزامية:"
                          % (text, state["number"],
                             state["emp"]["name"], state["day"],
                             VIOLATION_KINDS[kind]),
                          buttons=[[("✖ إلغاء", "cancel")]])
                return
            if text == "إلغاء مخالفة/خصم مسجل":
                emp = self.data.employees[state["idx"]]
                items = violations_of(emp)
                if not items:
                    self.send(chat_id, "لا مخالفة مسجلة لهذا العامل.",
                              buttons=self.status_buttons(
                                  edit=True, emp=emp,
                                  day=state["day"]))
                    return
                labels, rows = {}, []
                for item in items:
                    label = violation_text(state["number"],
                                           emp["name"], item)
                    labels[label] = item.get("id")
                    rows.append([(label, "vcancel")])
                rows.append([("تراجع", "vback")])
                self.states[chat_id] = {
                    "step": "violation_cancel_pick",
                    "idx": state["idx"], "number": state["number"],
                    "labels": labels}
                self.send(chat_id,
                          "اختر ما تريد إلغاءه من مخالفات %d — %s:"
                          % (state["number"], emp["name"]),
                          buttons=rows)
                return
            if text == "🕐 نسيت تحضيره":
                self._start_forgot(chat_id, state["idx"],
                                   state["number"], state["day"])
                return
            if text == "دوام اليوم":
                self._start_today(chat_id, state["idx"],
                                  state["number"], state["day"])
                return
            if text == "🌙 عمل ليلاً":
                self.states[chat_id] = {
                    "step": "night_pick", "idx": state["idx"],
                    "number": state["number"],
                    "name": state["emp"]["name"], "day": state["day"]}
                self.send(chat_id,
                          "🌙 %d — %s — يوم %d عمل ليلاً، متى انتهى "
                          "فجراً؟\nسيرتاح 12 ساعة ويداوم عصراً بنفس "
                          "الرقم، وشفته الأصلي لا يتغير لباقي الأيام."
                          % (state["number"], state["emp"]["name"],
                             state["day"]),
                          buttons=self.night_buttons())
                return
            if text == "🌙 إلغاء استثناء العمل الليلي":
                emp, day = state["emp"], state["day"]
                supervisor = self.sup_name(chat_id)
                done = self.data.cancel_night_exception(
                    state["idx"], day,
                    source="البوت — %s" % supervisor)
                self.states.pop(chat_id, None)
                self.on_change()
                if done:
                    today = self._today()
                    if day == today.day:
                        for key in list(self._absent_local()):
                            if key.startswith(today.isoformat() + "|"):
                                self.refresh_absent_alert(key, today)
                        self.check_absent_alerts(self._now())
                    self.send(chat_id,
                              "🌙 أُلغي استثناء العمل الليلي لرقم %d — "
                              "%s — يوم %d، ورجع لشفته الأصلي ✓"
                              % (state["number"], emp["name"], day),
                              buttons=self.main_buttons(chat_id))
                else:
                    self.send(chat_id,
                              "لا يوجد استثناء عمل ليلي لهذا العامل، "
                              "ولم يتغير شيء.",
                              buttons=self.main_buttons(chat_id))
                return
            if text == "🗑 إلغاء التحضير":
                # لا يلغي اليوم كاملاً فوراً: يسأل بالشفت مع الوقت
                emp, day = state["emp"], state["day"]
                options = self.data.cancel_options(state["idx"], day)
                if not options and not emp.get(
                        "days", {}).get(str(day)):
                    self.send(chat_id,
                              "لا تحضير مسجل برقم %d — %s — يوم %d، "
                              "فلا شيء يُلغى."
                              % (state["number"], emp["name"], day),
                              buttons=self.status_buttons(
                                  edit=True, emp=emp, day=day))
                    return
                labels = {}
                rows = []
                for option in options:
                    label = "إلغاء " + option["text"]
                    labels[label] = option["which"]
                    rows.append([(label, "cancel_shift")])
                rows.append([("إلغاء اليوم كاملاً", "cancel_all")])
                rows.append([("تراجع", "cancel_back")])
                self.states[chat_id] = dict(
                    state, step="cancel_pick", labels=labels,
                    options=options)
                self.send(chat_id,
                          "إلغاء تحضير رقم %d — %s — يوم %d:\n"
                          "إلغاء تحضير الصباح أم الظهر أم العصرية؟ "
                          "اختر الشفت بوقته:"
                          % (state["number"], emp["name"], day),
                          buttons=rows)
                return
            if text in STATUSES or (text.isdigit()
                                    and 1 <= int(text) <= len(STATUSES)):
                status = (text if text in STATUSES
                          else STATUSES[int(text) - 1])
                if status == "غائب" and len(
                        self.data.effective_periods(
                            state["emp"], state["day"])) == 2:
                    self._absent_pick_prompt(
                        chat_id, state, state["idx"],
                        state["number"], state["day"])
                    return
                if status == "إجازة":
                    self.states.pop(chat_id, None)
                    self.send(chat_id,
                              "الإجازة تُضبط من لوحة التحكم: اضغط "
                              "على العامل واختر «إجازة» ثم من تاريخ "
                              "إلى تاريخ ونوعها.",
                              buttons=self.main_buttons(chat_id))
                    return
                if status == "حاضر" and not self.has_bulk(chat_id):
                    self.states.pop(chat_id, None)
                    self.send(chat_id,
                              "التحضير الكامل صلاحية تُمنح من المدير "
                              "فقط، وليست ممنوحة لك.",
                              buttons=self.main_buttons(chat_id))
                    return
                emp, day = state["emp"], state["day"]
                supervisor = self.settings.get("names", {}).get(
                    str(chat_id), "مشرف")
                self.data.set_status(
                    emp, day, status, source="البوت — %s" % supervisor,
                    number=state["number"], time_text=time_text)
                self.states.pop(chat_id, None)
                self.on_change()
                self.send(chat_id,
                          "تم التعديل: رقم %d — %s — يوم %d: «%s» ← «%s» "
                          "الساعة %s ✓"
                          % (state["number"], emp["name"], day,
                             state.get("old", ""), status, time_text),
                          buttons=self.main_buttons(chat_id))
                return
            self.send(chat_id, "اختر الحالة الصحيحة من الكيبورد:",
                      buttons=self.status_buttons(
                          edit=True, emp=state["emp"], day=state["day"]))
            return
        if text == "جماعي":
            if not self.has_bulk(chat_id):
                self.send(chat_id,
                          "«تحضير جماعي ليوم» صلاحية تُمنح من المدير "
                          "فقط، وليست ممنوحة لك.",
                          buttons=self.main_buttons(chat_id))
                return
            self.states[chat_id] = {"step": "bulk_day"}
            self.send(chat_id, "تحضير جماعي: اختر اليوم أولاً:",
                      buttons=self.day_buttons())
            return
        if state and state.get("step") == "bulk_day":
            days = period_days(self.data.year, self.data.month)
            if text == "اليوم":
                day = self._today().day
            elif text.isdigit() and int(text) in days:
                day = int(text)
            else:
                self.send(chat_id, "اختر اليوم من الكيبورد:",
                          buttons=self.day_buttons())
                return
            self.states[chat_id] = {"step": "bulk_numbers", "day": day,
                                    "count": 0}
            self.send(chat_id,
                      "يوم %d (%d/%d): أرسل رقم العامل، ثم الرقم الذي "
                      "بعده، وهكذا. كل رقم يُحضَّر حاضراً مباشرة. "
                      "وعند الانتهاء اضغط «✔ انتهاء»."
                      % (day, self.data.month, self.data.year),
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        if state and state.get("step") == "bulk_numbers":
            if text == "انتهاء":
                count = state.get("count", 0)
                day = state.get("day")
                self.states.pop(chat_id, None)
                self.send(chat_id,
                          "انتهى التحضير الجماعي ليوم %d: حُضّر %d عاملاً ✓"
                          % (day, count), buttons=self.main_buttons(chat_id))
                return
            numbers = [int(n) for n in re.findall(r"\d{4}", text)]
            if numbers:
                supervisor = self.settings.get("names", {}).get(
                    str(chat_id), "مشرف")
                outcome = self._bulk_status(
                    numbers, state["day"], "حاضر", time_text,
                    supervisor)
                if outcome is None:
                    self.send(chat_id,
                              "⚠️ لم يُحفظ التحضير الجماعي، أعد "
                              "الإرسال. لم يُسجل شيء.",
                              buttons=[[("✔ انتهاء", "finish")]])
                    return
                done, skipped, missing = outcome
                state["count"] = state.get("count", 0) + len(done)
                self.on_change()
                lines = []
                if done:
                    lines.append("✓ حُضّر حاضراً يوم %d الساعة %s:\n%s"
                                 % (state["day"], time_text,
                                    "\n".join(done)))
                if skipped:
                    lines.append("⚠️ محضّر من قبل ولن يتكرر:\n%s"
                                 % "\n".join(skipped))
                if missing:
                    lines.append("لا يوجد عامل برقم: %s"
                                 % "، ".join(missing))
                lines.append("المجموع %d. أرسل أرقاماً أخرى أو "
                             "«✔ انتهاء»." % state.get("count", 0))
                self.send(chat_id, "\n".join(lines),
                          buttons=[[("✔ انتهاء", "finish")]])
                return
            self.send(chat_id, "أرسل رقم العامل فقط، أو «✔ انتهاء».",
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        if text in ("✅ تحضير يومي", "📅 تحضير يوم معين"):
            mode = "today" if text.startswith("✅") else "day"
            self.states[chat_id] = {"mode": mode}
            label = "التحضير اليومي" if mode == "today" else "تحضير يوم معين"
            self.send(chat_id, "%s: أرسل رقم العامل فقط." % label,
                      buttons=[[("🏠 القائمة الرئيسية", "home")]])
            return
        if text == "تحديث":
            self._page_redirect(
                chat_id, "زر «تحديث» أُلغي، والصفحة تحدّث نفسها")
            return

        if text == "مخالفات":
            self._page_redirect(
                chat_id, "المخالفات في مركز الإجازات والمخالفات")
            return
        if state and state.get("step") == "violations_menu":
            kinds = {"إنذار": "warning", "مخالفة": "violation",
                     "خصم": "deduction"}
            if text in kinds:
                kind = kinds[text]
                self.states[chat_id] = {
                    "step": "violation_number", "kind": kind}
                self.send(chat_id,
                          "%s: أرسل رقم العامل."
                          % VIOLATION_KINDS[kind],
                          buttons=[[("✖ إلغاء", "cancel")]])
                return
            if text == "تقرير المخالفات":
                self.send(chat_id, self.violations_text(),
                          buttons=self.violations_buttons())
                return
            if text == "إلغاء":
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي، لم يُسجل شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            self.send(chat_id, "مخالفات: اختر:",
                      buttons=self.violations_buttons())
            return
        if state and state.get("step") == "violation_number":
            if text == "إلغاء":
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي، لم يُسجل شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            number = int(text) if text.isdigit() else 0
            idx = number - NUMBER_BASE
            emp = (self.data.employees[idx]
                   if 0 <= idx < len(self.data.employees) else None)
            if emp is None or not emp.get("name", "").strip():
                self.send(chat_id,
                          "لا يوجد عامل بهذا الرقم. أرسل رقم "
                          "العامل الصحيح:",
                          buttons=[[("✖ إلغاء", "cancel")]])
                return
            base = {"kind": state["kind"], "idx": idx,
                    "number": number, "name": emp["name"],
                    "day": self._today().day, "amount": None}
            if state["kind"] == "deduction":
                # من قائمة مخالفات: المبلغ أولاً ثم الملاحظة
                self.states[chat_id] = dict(
                    base, step="violation_amount_first")
                self.send(chat_id,
                          "خصم رقم %d — %s:\nاكتب مبلغ الخصم "
                          "بالريال، مثل 150:"
                          % (number, emp["name"]),
                          buttons=[[("✖ إلغاء", "cancel")]])
            else:
                self.states[chat_id] = dict(
                    base, step="violation_note")
                self.send(chat_id,
                          "%s رقم %d — %s — يوم %d:\nاكتب ملاحظة "
                          "%s (السبب) — إلزامية:"
                          % (VIOLATION_KINDS[state["kind"]], number,
                             emp["name"], base["day"],
                             VIOLATION_KINDS[state["kind"]]),
                          buttons=[[("✖ إلغاء", "cancel")]])
            return
        if state and state.get("step") == "violation_amount_first":
            if text == "إلغاء":
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي، لم يُسجل شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            amount = parse_amount(text)
            if amount is None:
                self.send(chat_id,
                          "⚠️ المبلغ غير صحيح. اكتب مبلغ الخصم "
                          "بالريال، مثل 150:",
                          buttons=[[("✖ إلغاء", "cancel")]])
                return
            self.states[chat_id] = dict(
                state, step="violation_note", amount=amount)
            self.send(chat_id,
                      "خصم رقم %d — %s — %s ريال:\nاكتب ملاحظة "
                      "الخصم (السبب) — إلزامية:"
                      % (state["number"], state["name"],
                         amount_text(amount)),
                      buttons=[[("✖ إلغاء", "cancel")]])
            return
        if state and state.get("step") == "violation_note":
            if text in ("الرئيسية", "إلغاء", "انتهاء"):
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي، لم يُسجل شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            note = text.strip()
            if len(note) < 2:
                self.send(chat_id,
                          "⚠️ الملاحظة إلزامية: اكتب سبب %s."
                          % VIOLATION_KINDS[state["kind"]])
                return
            if state["kind"] == "deduction" and \
                    state.get("amount") is None:
                self.states[chat_id] = dict(
                    state, step="violation_amount", note=note)
                self.send(chat_id,
                          "اكتب مبلغ الخصم بالريال، مثل 150:")
                return
            self._apply_violation(chat_id, state, note, time_text)
            return
        if state and state.get("step") == "violation_amount":
            if text in ("الرئيسية", "إلغاء", "انتهاء"):
                self.states.pop(chat_id, None)
                self.send(chat_id, "أُلغي، لم يُسجل شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            amount = parse_amount(text)
            if amount is None:
                self.send(chat_id,
                          "⚠️ المبلغ غير صحيح. اكتب مبلغ الخصم "
                          "بالريال، مثل 150:")
                return
            self._apply_violation(chat_id, dict(state, amount=amount),
                                  state["note"], time_text)
            return
        if state and state.get("step") == "violation_cancel_pick":
            labels = state.get("labels", {})
            if text in ("تراجع", "الرئيسية", "إلغاء"):
                self.states.pop(chat_id, None)
                self.send(chat_id, "تراجعت، لم يُلغَ شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            if text in labels:
                self.states[chat_id] = dict(
                    state, step="violation_cancel_confirm",
                    record_id=labels[text], label=text)
                self.send(chat_id,
                          "تأكيد إلغاء: %s؟" % text,
                          buttons=[[("✔ تأكيد الإلغاء", "vconfirm")],
                                   [("تراجع", "vback")]])
                return
            self.send(chat_id, "اختر من الأزرار ما تريد إلغاءه:")
            return
        if state and state.get("step") == "violation_cancel_confirm":
            if text in ("تراجع", "الرئيسية", "إلغاء"):
                self.states.pop(chat_id, None)
                self.send(chat_id, "تراجعت، لم يُلغَ شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            if text == "✔ تأكيد الإلغاء":
                supervisor = self.sup_name(chat_id)
                record = self.data.cancel_violation(
                    state["idx"], state["record_id"], by=supervisor,
                    source="البوت — %s" % supervisor)
                self.states.pop(chat_id, None)
                self.on_change()
                self.send(chat_id,
                          ("أُلغي: %s ✓" % state["label"]) if record
                          else "لم يعد موجوداً، لم يتغير شيء.",
                          buttons=self.main_buttons(chat_id))
                return
            self.send(chat_id, "اضغط «✔ تأكيد الإلغاء» أو «تراجع».")
            return
        if text == "لم يحضروا":
            self._page_redirect(chat_id, "«لم يُحضّروا اليوم»")
            return
        if text == "من لم يخرج":
            self._page_redirect(chat_id, "«من لم يخرج»")
            return
        if text in ("دخول جماعي", "غياب جماعي", "خروج جماعي"):
            self._page_redirect(
                chat_id, "الدخول والخروج والغياب الجماعي")
            return
        if state and state.get("step") == "bulk_absent_pick":
            if text in ("إلغاء", "انتهاء", "الرئيسية"):
                self._bulk_absent_finish(chat_id, state,
                                         cancelled=True)
                return
            if text in ("غياب الشفت الصباحي", "الصباحي", "صباحي"):
                self._bulk_absent_choose(chat_id, state, "morning",
                                         time_text)
                return
            if text in ("غياب الشفت المسائي", "المسائي", "مسائي"):
                self._bulk_absent_choose(chat_id, state, "evening",
                                         time_text)
                return
            number = state["queue"][0] if state.get("queue") else 0
            idx = number - NUMBER_BASE
            emp = (self.data.employees[idx]
                   if 0 <= idx < len(self.data.employees) else None)
            self.send_inline(
                chat_id,
                "%d — %s: شفتان، غياب الشفت الصباحي أم المسائي؟"
                % (number, emp["name"] if emp else ""),
                [[("غياب الشفت الصباحي",
                   "bulkabs:morning:%d" % number),
                  ("غياب الشفت المسائي",
                   "bulkabs:evening:%d" % number)],
                 [("✖ إلغاء", "bulkabs:cancel")]])
            return
        if state and state.get("step") == "bulk_kind":
            if text == "انتهاء":
                count = state.get("count", 0)
                self.states.pop(chat_id, None)
                self.send(chat_id, "انتهى: %d عاملاً ✓" % count,
                          buttons=self.main_buttons(chat_id))
                return
            numbers = [int(n) for n in re.findall(r"\d{4}", text)]
            if numbers:
                supervisor = self.settings.get("names", {}).get(
                    str(chat_id), "مشرف")
                today = self._today()
                day = today.day
                if state["kind"] == "in":
                    outcome = self._bulk_punch(
                        numbers, "in", day, time_text, supervisor)
                    if outcome is None:
                        self.send(chat_id,
                                  "⚠️ لم يُحفظ الدخول الجماعي، أعد "
                                  "الإرسال. لم يُسجل شيء.",
                                  buttons=[[("✔ انتهاء", "finish")]])
                        return
                    done, skipped, _early = outcome
                else:
                    self._bulk_absent_start(
                        chat_id, numbers, time_text,
                        count=state.get("count", 0))
                    return
                state["count"] = state.get("count", 0) + len(done)
                self.on_change()
                lines = []
                if done:
                    lines.append("✓ يوم %d (%d/%d) الساعة %s:\n%s"
                                 % (day, today.month, today.year,
                                    time_text, "\n".join(done)))
                if skipped:
                    lines.append("⚠️ لم يُسجل:\n%s" % "\n".join(skipped))
                lines.append("المجموع %d. أرسل أرقاماً أخرى أو "
                             "«✔ انتهاء»." % state.get("count", 0))
                self.send(chat_id, "\n".join(lines),
                          buttons=[[("✔ انتهاء", "finish")]])
                if getattr(self, "_noon_candidates", None):
                    self._noon_prompt(
                        chat_id, self._noon_candidates, time_text)
                    self._noon_candidates = []
                return
            self.send(chat_id, "أرسل أرقام العمال، أو «✔ انتهاء».",
                      buttons=[[("✔ انتهاء", "finish")]])
            return
        if text == "الرئيسية":
            self.states.pop(chat_id, None)
            self.send(chat_id, "كل التحضير في «📱 صفحة الحضور» داخل تلقرام، "
                               "اضغط زرها في الكيبورد:", buttons=self.main_buttons(chat_id))
            return
        if text in ("ملخص", "الملخص"):
            self.states.pop(chat_id, None)
            self.send(chat_id, self.summary_text(),
                      buttons=self.main_buttons(chat_id))
            return
        if state and state.get("step") == "pick_name" and text.isdigit():
            idx = int(text) - 1
            if 0 <= idx < len(state["matches"]):
                emp = state["matches"][idx]
                self.states[chat_id] = {"step": "pick_status", "emp": emp}
                self.send(chat_id, "%s — اختر الحالة:" % emp["name"],
                          buttons=self.status_buttons())
                return
        if state and state.get("step") == "pick_status" and \
                text == "🕐 نسيت تحضيره":
            emp = state["emp"]
            idx = next((i for i, e in enumerate(self.data.employees)
                        if e is emp), None)
            if idx is None:
                idx = next((i for i, e in enumerate(
                    self.data.employees)
                    if e.get("name", "") == emp.get("name", "")
                    and emp.get("name", "").strip()), None)
            if idx is None:
                self.states.pop(chat_id, None)
                self.send(chat_id, "لا يوجد هذا العامل في الكشف.",
                          buttons=self.main_buttons(chat_id))
                return
            number = int(state.get("number") or emp_number(idx))
            if state.get("mode") == "today":
                self._start_forgot(chat_id, idx, number,
                                   self._today().day)
            else:
                # تحضير يوم معين: اليوم المختار يمرَّر للتصحيح
                self.states[chat_id] = {
                    "step": "forgot_day", "idx": idx,
                    "number": number}
                self.send(chat_id,
                          "🕐 نسيت تحضيره: رقم %d — %s\n"
                          "اختر اليوم المراد تصحيحه:"
                          % (number, emp["name"]),
                          buttons=self.day_buttons(emp))
            return
        if state and state.get("step") == "pick_status" and (
                text.isdigit() or text in STATUSES):
            idx = STATUSES.index(text) if text in STATUSES else int(text) - 1
            if 0 <= idx < len(STATUSES):
                emp = state["emp"]
                status = STATUSES[idx]
                if status == "إجازة":
                    self.states.pop(chat_id, None)
                    self.send(chat_id,
                              "الإجازة تُضبط من لوحة التحكم: اضغط "
                              "على العامل واختر «إجازة» ثم من تاريخ "
                              "إلى تاريخ ونوعها.",
                              buttons=self.main_buttons(chat_id))
                    return
                if state.get("mode") == "today":
                    self.states[chat_id] = {"step": "pick_day", "emp": emp,
                                            "status": status,
                                            "number": state.get("number", "")}
                    self.handle(chat_id, "اليوم", time_text=time_text)
                    return
                self.states[chat_id] = {"step": "pick_day", "emp": emp,
                                        "status": status,
                                        "number": state.get("number", "")}
                self.send(chat_id,
                          "رقم %s — %s: %s\nاختر اليوم:"
                          % (state.get("number", ""), emp["name"], status),
                          buttons=self.day_buttons(emp))
                return
        if state and state.get("step") == "pick_day":
            days = period_days(self.data.year, self.data.month)
            if text == "اليوم":
                day = self._today().day
                if day not in days:
                    self.send(chat_id, "اليوم خارج فترة الكشف المفتوحة "
                                       "(%d/%d)." % (self.data.month,
                                                      self.data.year))
                    return
            elif text.isdigit() and int(text) in days:
                day = int(text)
            else:
                self.send(chat_id, "أرسل «اليوم» أو رقم يوم من الفترة "
                                   "(26 إلى 25).",
                          buttons=self.day_buttons(state["emp"]))
                return
            emp, status = state["emp"], state["status"]
            if status == "غائب":
                idx = next((i for i, e in enumerate(
                    self.data.employees) if e is emp), None)
                if idx is None:
                    idx = int(state.get("number") or 1001) - NUMBER_BASE
                if len(self.data.effective_periods(emp, day)) == 2:
                    self._absent_pick_prompt(
                        chat_id, state, idx,
                        int(state.get("number") or emp_number(idx)),
                        day)
                    return
            if status == "حاضر" and not self.has_bulk(chat_id):
                self.states.pop(chat_id, None)
                self.send(chat_id,
                          "التحضير الكامل صلاحية تُمنح من المدير فقط، "
                          "وليست ممنوحة لك. حضّر دخوله من صفحة "
                          "الحضور فيكتمل بالخروج.",
                          buttons=self.main_buttons(chat_id))
                return
            existing = emp.get("days", {}).get(str(day), "")
            if existing:
                self.states.pop(chat_id, None)
                clock = emp.get("times", {}).get(str(day), "")
                self.send(
                    chat_id,
                    "⚠️ رقم %s — %s محضّر من قبل يوم %d: %s%s، "
                    "ولن يتكرر تحضيره. لتغييره استخدم «✏️ تعديل "
                    "تحضير عامل»."
                    % (state.get("number", ""), emp["name"], day,
                       existing,
                       " الساعة " + clock if clock else ""),
                    buttons=self.main_buttons(chat_id))
                return
            supervisor = self.settings.get("names", {}).get(
                str(chat_id), "مشرف")
            self.data.set_status(emp, day, status,
                                 source="البوت — %s" % supervisor,
                                 number=state.get("number", ""),
                                 time_text=time_text)
            self.states.pop(chat_id, None)
            self.on_change()
            self.send(chat_id, "تم: رقم %s — %s — %s — يوم %d (%d/%d) "
                      "الساعة %s ✓\n"
                      "أرسل رقم عامل آخر أو اضغط زراً:"
                      % (state.get("number", ""), emp["name"], status, day,
                         self.data.month, self.data.year, time_text),
                      buttons=self.main_buttons(chat_id))
            return
        if text in ("قائمة", "القائمة", "العمال"):
            self.states.pop(chat_id, None)
            lines = ["أرقام عمال الأجانب:"]
            lines += ["%d. %s (%s)" % (emp_number(i), e["name"],
                                       self.data.shift_label(i))
                      for i, e in enumerate(self.data.employees)
                      if e.get("name", "").strip()]
            self.send(chat_id, "\n".join(lines),
                      buttons=self.main_buttons(chat_id))
            return
        # الرقم وحده: دخول الشفت فقط أول ما يُكتب — نصف دوام
        # ويكتمل حاضراً عند الخروج، ليس تحضيراً كاملاً ولا
        # خيارات حالة ولا يوم — إلا في «تحضير يوم معين» فيبقى
        # يطلب الحالة ثم اليوم كما هو
        if text.isdigit():
            number = int(text)
            named = [(i, e) for i, e in enumerate(self.data.employees)
                     if e.get("name", "").strip()]
            for i, emp in named:
                if emp_number(i) == number:
                    mode = (state or {}).get("mode", "")
                    if mode != "day":
                        punch_state = {"step": "punch", "kind": "in",
                                       "count": 0}
                        self.states[chat_id] = punch_state
                        self._punch_number(chat_id, punch_state, number,
                                           time_text)
                        return
                    if self.data.shift_of(i) is None:
                        self.states[chat_id] = {
                            "step": "choose_shift", "idx": i,
                            "number": number, "kind": "status",
                            "mode": mode, "time_text": time_text,
                            "count": 0}
                        self.send(
                            chat_id,
                            "%d — %s: لم يُضبط شفته بعد. "
                            "كم شفت هذا العامل؟ اختر:"
                            % (number, emp["name"]),
                            buttons=self.shift_choice_buttons() + [
                                     [("✖ إلغاء", "cancel")]])
                        return
                    self.states[chat_id] = {"step": "pick_status",
                                            "emp": emp, "number": number,
                                            "mode": mode}
                    self.send(chat_id,
                              "رقم %d — %s (%s)\nاختر الحالة:"
                              % (number, emp["name"],
                                 self.data.shift_label(i)),
                              buttons=self.status_buttons())
                    return
            self.send(chat_id, "لا يوجد عامل برقم %d في كشف الأجانب."
                      % number, buttons=self.main_buttons(chat_id))
            return
        self.send(chat_id, "كل التحضير في «📱 صفحة الحضور» داخل تلقرام، "
                      "اضغط زرها في الكيبورد:",
                  buttons=self.main_buttons(chat_id))

    def _noon_prompt(self, chat_id, queue, entry_time):
        """عامل شفتان داخل منذ الصباح بلا خروج ظهر وحاول
        المشرف دخوله العصري: سبب واضح وخيار فوري، لا رفض صامت."""
        queue = list(queue)
        number = queue[0]
        idx = number - NUMBER_BASE
        today = self._today()
        with self.data.period_context(today):
            emp = self.data.employees[idx]
            in1 = self.data.noon_return_candidate(
                idx, today.day, entry_time) or ""
            name = emp["name"]
        self.states[chat_id] = {
            "step": "noon_return", "queue": queue,
            "entry_time": entry_time, "name": name, "in1": in1}
        self.send(chat_id,
                  "⚠️ %d — %s داخل منذ %s ولم يُسجل خروجه ظهراً، "
                  "فلا دخول عصرية له قبل حسم خروجه الظهر.\n"
                  "إن كان خرج ظهراً وعاد العصرية اضغط «خرج ظهراً "
                  "وعاد» فيُسجل خروج ظهر ثم دخوله العصرية بوقت "
                  "رسالتك %s. وإن بقي داخلاً اضغط «بقي داخلاً» "
                  "فيبقى كما هو."
                  % (number, name, in1, entry_time),
                  buttons=[[("خرج ظهراً وعاد", "noon_return")],
                           [("بقي داخلاً", "noon_stay")]])

    def _noon_next(self, chat_id, state):
        queue = state.get("queue", [])[1:]
        if queue:
            self._noon_prompt(chat_id, queue, state["entry_time"])
        else:
            self.states.pop(chat_id, None)

    def _noon_apply(self, chat_id, state, exit_time):
        with self.data.period_context(self._today()):
            self._noon_apply_inner(chat_id, state, exit_time)

    def _noon_apply_inner(self, chat_id, state, exit_time):
        number = state["queue"][0]
        idx = number - NUMBER_BASE
        emp = self.data.employees[idx]
        today = self._today()
        day = today.day
        supervisor = self.settings.get("names", {}).get(
            str(chat_id), "مشرف")
        source = "البوت — %s" % supervisor
        in1 = emp.get("punches", {}).get(str(day), {}).get("in1", "")
        if not (in1 < exit_time < state["entry_time"]):
            self.send(chat_id,
                      "⚠️ وقت خروج الظهر يجب أن يكون بعد دخوله "
                      "الصباحي %s وقبل دخوله العصرية %s. اكتبه "
                      "ساعة:دقائق أو اضغط «12:00 ظهراً»:"
                      % (in1, state["entry_time"]),
                      buttons=[[("12:00 ظهراً", "noon12")],
                               [("✖ إلغاء", "cancel")]])
            return
        snapshot = copy.deepcopy(emp)
        try:
            with self.data.batch():
                out = self.data.punch_verified(
                    idx, "out", day, exit_time, source=source,
                    date=today)
                if not out["ok"]:
                    raise SaveError(out["reason"])
                entered = self.data.punch_verified(
                    idx, "in", day, state["entry_time"],
                    source=source, date=today)
                if not entered["ok"]:
                    raise SaveError(entered["reason"])
                self.data.log(
                    "خرج ظهراً وعاد رقم %d — %s — يوم %d: خروج "
                    "ظهر %s ثم دخول عصرية %s"
                    % (number, emp["name"], day, exit_time,
                       state["entry_time"]), source)
        except SaveError:
            self.data.employees[idx] = snapshot
            self.data._set_baseline()
            self.send(chat_id,
                      "⚠️ لم يُحفظ خروج ظهر ودخول عصرية %d — %s، "
                      "أعد الإرسال. لم يُسجل شيء."
                      % (number, emp["name"]),
                      buttons=self.main_buttons(chat_id))
            self.states.pop(chat_id, None)
            return
        bad = self.data.verify_many_on_disk(
            [(idx, day, "out", exit_time, None),
             (idx, day, "in", state["entry_time"], None)], date=today)
        if bad:
            self.send(chat_id,
                      "⚠️ لم يُحفظ خروج ظهر ودخول عصرية %d — %s، "
                      "أعد الإرسال." % (number, emp["name"]),
                      buttons=self.main_buttons(chat_id))
            self.states.pop(chat_id, None)
            return
        self.on_change()
        self.send(chat_id,
                  "✓ %d — %s — يوم %d (%d/%d): سُجل خروجه ظهراً "
                  "%s ثم دخوله العصرية %s."
                  % (number, emp["name"], day, today.month,
                     today.year, arabic_clock(exit_time),
                     arabic_clock(state["entry_time"])),
                  buttons=self.main_buttons(chat_id))
        self._noon_next(chat_id, state)

    def _punch_number(self, chat_id, state, number, time_text,
                      off_confirmed=False):
        for i, emp in enumerate(self.data.employees):
            if emp_number(i) == number and emp.get("name", "").strip():
                if self.data.shift_of(i) is None and not \
                        today_exception_of(emp, self._today().day):
                    self.states[chat_id] = {
                        "step": "choose_shift", "idx": i,
                        "number": number, "kind": state["kind"],
                        "time_text": time_text,
                        "count": state.get("count", 0)}
                    self.send(chat_id,
                              "%d — %s: لم يُضبط شفته بعد. اختر شفته:"
                              % (number, emp["name"]),
                              buttons=self.shift_choice_buttons() + [
                                       [("✖ إلغاء", "cancel")]])
                    return
                supervisor = self.settings.get("names", {}).get(
                    str(chat_id), "مشرف")
                today = self._today()
                day = today.day
                if state["kind"] == "in" and not off_confirmed:
                    info = self.data.off_shift_info(i, day, time_text)
                    if info:
                        # تنبيه قبل الحفظ (فكرة 1): لا تسجيل إلا
                        # بتأكيد صريح أنه يقصد هذا العامل
                        self.states[chat_id] = {
                            "step": "off_shift_confirm",
                            "number": number, "time_text": time_text,
                            "count": state.get("count", 0)}
                        self.send_inline(
                            chat_id,
                            "⚠️ انتبه، هذا تحضير في غير دوامه\n"
                            "%d — %s\nدوامه %s، والآن %s\n"
                            "هل أنت متأكد أنك تقصده هو؟"
                            % (number, emp["name"],
                               info["shift_label"],
                               arabic_clock(time_text)),
                            [[("✖ إلغاء، خطأ", "offshift:no")],
                             [("نعم، حضّره", "offshift:yes")]])
                        return
                try:
                    result = self.data.punch_verified(
                        i, state["kind"], day, time_text,
                        source="البوت — %s" % supervisor, date=today)
                except SaveError:
                    self.send(chat_id,
                              "⚠️ لم يُحفظ %s %d — %s، أعد الإرسال. "
                              "لم يُسجل شيء."
                              % ("دخول" if state["kind"] == "in"
                                 else "خروج", number, emp["name"]),
                              buttons=[[("✔ انتهاء", "finish")]])
                    return
                if not result["ok"]:
                    if state["kind"] == "in" and \
                            self.data.noon_return_candidate(
                                i, day, time_text):
                        self._noon_prompt(chat_id, [number],
                                          time_text)
                        return
                    self.send(chat_id,
                              "⚠️ لم يُسجل %s %d — %s — يوم %d "
                              "(%d/%d): %s."
                              % ("دخول" if state["kind"] == "in"
                                 else "خروج", number, emp["name"],
                                 day, today.month, today.year,
                                 result["reason"]),
                              buttons=[[("✔ انتهاء", "finish")]])
                    return
                label = result["label"]
                state["count"] = state.get("count", 0) + 1
                self.on_change()
                if state["kind"] == "in":
                    self.notify_off_shift(i, result["day"],
                                          time_text, supervisor)
                if (state["kind"] == "out"
                        and self.data.early_exit(
                            i, result["day"], time_text)):
                    self.states[chat_id] = {
                        "step": "exit_reason",
                        "queue": [(i, number, result["day"])],
                        "back": "punch", "count": state["count"]}
                    self.send(chat_id,
                              "✓ %d — %s %s يوم %d الساعة %s، لكنه "
                              "خرج قبل انتهاء دوامه. ما السبب؟ اكتبه "
                              "وسيُحفظ في ملف العامل:"
                              % (number, emp["name"], label,
                                 result["day"], time_text))
                    return
                self.send(chat_id,
                          "✓ %d — %s (%s) %s يوم %d (%d/%d) "
                          "الساعة %s (المجموع %d). التالي أو "
                          "«✔ انتهاء»."
                          % (number, emp["name"],
                             self.data.day_shift_label(i, day),
                             label, result["day"], today.month,
                             today.year, arabic_clock(time_text),
                             state["count"]),
                          buttons=[[("✔ انتهاء", "finish")]])
                return
        self.send(chat_id, "لا يوجد عامل برقم %d." % number,
                  buttons=[[("✔ انتهاء", "finish")]])

    def handle_photo(self, chat_id, file_id, time_text="",
                     msg_date=None, update_id=None):
        # التنزيل والقراءة في الخلفية، وتعديل حالة المشرف
        # والتسجيل في طابور المعالجة الرئيسي وحده: مشرفان
        # معاً لا تتزاحم حالتاهما ولا تحبس صورة رسائل الآخر
        with self._photo_sem:
            self._handle_photo_bg(chat_id, file_id, time_text,
                                  msg_date, update_id)

    def _handle_photo_bg(self, chat_id, file_id, time_text="",
                         msg_date=None, update_id=None):
        if chat_id not in self.settings.setdefault("supervisors", []):
            self.send(chat_id, "هذا بوت كشف الأجانب للمشرفين فقط.\n"
                               "أرسل كود المشرفين للربط.")
            self.queue.put(("ack", update_id))
            return
        if not time_text:
            time_text = self._now().strftime("%H:%M")
        try:
            info = self.api("getFile", {"file_id": file_id}, timeout=10)
            file_path = info["result"]["file_path"]
            token = self.settings.get("token", "").strip()
            url = ("https://api.telegram.org/file/bot%s/%s"
                   % (token, file_path))
            data = None
            last_error = None
            for _attempt in range(4):
                try:
                    with urllib.request.urlopen(url, timeout=10) as resp:
                        data = resp.read()
                    break
                except Exception as exc:  # انقطاع اتصال مؤقت
                    last_error = exc
                    time.sleep(1.5)
            if data is None:
                raise RuntimeError("انقطع الاتصال أثناء تنزيل الصورة، "
                                   "أعد إرسالها. (%s)" % last_error)
            with tempfile.NamedTemporaryFile(
                    suffix=".jpg", delete=False) as tmp:
                tmp.write(data)
                image_path = tmp.name
            try:
                number = read_card_number(image_path)
                if number is None:
                    for crop_path in enhanced_card_crops(image_path):
                        try:
                            number = read_card_number(crop_path)
                        finally:
                            os.unlink(crop_path)
                        if number is not None:
                            break
            finally:
                os.unlink(image_path)
        except Exception as exc:
            self.send(chat_id, "تعذرت قراءة صورة الكرت.\n%s" % exc,
                      buttons=self.main_buttons(chat_id))
            self.queue.put(("ack", update_id))
            return
        if number is None:
            self.send(chat_id, "لم أقرأ رقماً واضحاً في الصورة. أعد "
                               "تصوير الكرت أو اكتب الرقم.",
                      buttons=self.main_buttons(chat_id))
            self.queue.put(("ack", update_id))
            return
        name = ""
        for i, emp in enumerate(self.data.employees):
            if emp_number(i) == number:
                name = emp.get("name", "").strip()
                break
        if not name:
            self.send(chat_id, "قرأت الرقم %d ولا يوجد عامل بهذا الرقم."
                      % number, buttons=self.main_buttons(chat_id))
            self.queue.put(("ack", update_id))
            return
        self.queue.put(("photo_done", chat_id, number, time_text,
                        msg_date, update_id))

    def photo_done(self, chat_id, number, time_text, msg_date=None):
        date = msg_date or self._today()
        if isinstance(date, str):
            date = datetime.date.fromisoformat(date)
        prev_date = getattr(self._local, "date", None)
        self._local.date = date
        try:
            with self.data.period_context(date):
                return self._photo_done_inner(chat_id, number, time_text)
        finally:
            self._local.date = prev_date

    def _photo_done_inner(self, chat_id, number, time_text):
        name = ""
        for i, emp in enumerate(self.data.employees):
            if emp_number(i) == number:
                name = emp.get("name", "").strip()
                break
        if not name:
            self.send(chat_id, "قرأت الرقم %d ولا يوجد عامل بهذا الرقم."
                      % number, buttons=self.main_buttons(chat_id))
            return
        state = self.states.get(chat_id)
        if state and state.get("step") in ("photo_confirm",
                                           "photo_shift"):
            state.setdefault("pending", []).append((number, time_text))
            self.send(chat_id, "وصل كرت %d — %s، سيظهر بعد اعتماد "
                               "الكرت الحالي." % (number, name))
            return
        self._photo_prompt(chat_id, number, time_text, [])

    def _photo_prompt(self, chat_id, number, time_text, pending):
        name, idx = "", None
        for i, emp in enumerate(self.data.employees):
            if emp_number(i) == number:
                name, idx = emp.get("name", "").strip(), i
                break
        if idx is not None and self.data.shift_of(idx) is None:
            self.states[chat_id] = {"step": "photo_shift", "idx": idx,
                                    "number": number,
                                    "time_text": time_text,
                                    "pending": pending}
            self.send(chat_id,
                      "الرقم %d — %s: لم يُضبط شفته بعد. اختر شفته:"
                      % (number, name),
                      buttons=self.shift_choice_buttons() + [
                               [("✖ إلغاء", "cancel")]])
            return
        self.states[chat_id] = {"step": "photo_confirm",
                                "number": number, "time_text": time_text,
                                "pending": pending}
        self.send(chat_id,
                  "الرقم %d — %s (%s)\nاعتمد دخوله أو خروجه:"
                  % (number, name,
                     self.data.day_shift_label(idx, self._today().day)
                     if idx is not None else ""),
                  buttons=[[("🟢 اعتماد دخول", "confirm_in"),
                            ("🔴 اعتماد خروج", "confirm_out")],
                           [("✖ إلغاء", "cancel")]])

    def handle_callback(self, chat_id, data, callback_id="",
                        message_id=None, time_text=""):
        try:
            with self.data.period_context(self._today()):
                return self._handle_callback_inner(
                    chat_id, data, callback_id, message_id, time_text)
        except Exception:
            self.states.pop(chat_id, None)
            raise

    def _handle_callback_inner(self, chat_id, data, callback_id="",
                               message_id=None, time_text=""):
        if not time_text:
            time_text = self._now().strftime("%H:%M")
        if str(data).startswith("offshift:cancel:"):
            self.handle_off_shift_callback(
                chat_id, data, callback_id, message_id)
            return
        if data in ("offshift:yes", "offshift:no"):
            # تأكيد/إلغاء تنبيه ما قبل الحفظ في البوت
            alert = ""
            if chat_id not in self.settings.get("supervisors", []) \
                    and not self.is_manager(chat_id):
                alert = "هذا بوت المشرفين فقط."
            state = self.states.get(chat_id) or {}
            if not alert and state.get("step") != \
                    "off_shift_confirm":
                alert = "انتهت هذه الرسالة، لم يُسجل شيء."
            self.answer_callback(callback_id, alert)
            if alert:
                if message_id:
                    self.edit_inline(chat_id, message_id, alert, [])
                return
            number = state["number"]
            count = state.get("count", 0)
            if data == "offshift:no":
                self.states[chat_id] = {"step": "punch",
                                        "kind": "in",
                                        "count": count}
                if message_id:
                    self.edit_inline(
                        chat_id, message_id,
                        "أُلغي، لم يُسجل دخول %d. أرسل الرقم "
                        "الصحيح أو «✔ انتهاء»." % number, [])
                return
            self.states[chat_id] = {"step": "punch", "kind": "in",
                                    "count": count}
            if message_id:
                self.edit_inline(
                    chat_id, message_id,
                    "أكّد المشرف تحضير %d في غير دوامه." % number,
                    [])
            self._punch_number(
                chat_id, self.states[chat_id], number,
                state["time_text"], off_confirmed=True)
            return
        if str(data).startswith("noshift:"):
            # تعيين شفت عامل بلا شفت من إشعار كل المشرفين:
            # أول اختيار يعتمد، ومن يكرر يرى من عيّنه ولا يتغير شيء
            alert = ""
            if chat_id not in self.settings.get("supervisors", []) \
                    and not self.is_manager(chat_id):
                alert = "هذا بوت المشرفين فقط."
            try:
                _tag, number_text, value_text = str(data).split(":")
                number, value = int(number_text), int(value_text)
                assert self.data.valid_shift(value, allow_archived=False)
            except Exception:
                number, value = 0, 0
                alert = alert or "انتهت هذه الرسالة."
            idx = number - NUMBER_BASE
            emp = (self.data.employees[idx]
                   if 0 <= idx < len(self.data.employees) else None)
            name = emp.get("name", "").strip() if emp else ""
            current = self.data.shift_of(idx) if name else None
            if not alert and current is not None:
                by = self.data.shift_assigned_by(idx)
                alert = ("تم تعيين %s لهذا العامل من قبل المشرف %s"
                         % (self.data.shift_name(current),
                            by)) if by else (
                    "تم تعيين %s لهذا العامل من قبل مشرف آخر"
                    % (self.data.shift_name(current)))
            self.answer_callback(callback_id, alert)
            if chat_id not in self.settings.get("supervisors", []) \
                    and not self.is_manager(chat_id):
                return
            if not name:
                self.edit_inline(
                    chat_id, message_id,
                    "انتهت هذه الرسالة، لم يُسجل شيء.", [])
                return
            if current is not None:
                self.edit_inline(chat_id, message_id, alert, [])
                return
            supervisor = self.sup_name(chat_id)
            handled = self.assign_shift(idx, value, by=supervisor)
            self.data.log(
                "تعيين شفت رقم %d — %s: %s من إشعار بلا شفت"
                % (number, name,
                   self.data.shift_name(value)),
                source="البوت — %s" % supervisor)
            self.on_change()
            if str(chat_id) not in handled:
                # إشعار قديم بلا معرّفات محفوظة: لا يمكن حذف رسائل
                # الباقين، فتُعدّل رسالة من عيّن وحدها بلا أزرار
                self.edit_inline(
                    chat_id, message_id,
                    "تم تعيين شفت رقم %d — %s: %s ✓"
                    % (number, name,
                       self.data.shift_name(value)), [])
            return
        if str(data).startswith("bulkabs:"):
            # اختيار غياب شفت من الشفتين في الغياب الجماعي
            alert = ""
            if chat_id not in self.settings.get("supervisors", []) \
                    and not self.is_manager(chat_id):
                alert = "هذا بوت المشرفين فقط."
            self.answer_callback(callback_id, alert)
            if alert:
                return
            state = self.states.get(chat_id)
            if data == "bulkabs:cancel":
                if state and state.get("step") == "bulk_absent_pick":
                    self._bulk_absent_finish(chat_id, state,
                                             cancelled=True)
                else:
                    self.edit_inline(
                        chat_id, message_id,
                        "أُلغي الغياب الجماعي، لم يُسجل شيء من "
                        "هذه الرسالة.", [])
                return
            if not state or state.get("step") != "bulk_absent_pick" \
                    or not state.get("queue"):
                self.edit_inline(
                    chat_id, message_id,
                    "انتهت هذه الرسالة، لم يُسجل شيء. افتح "
                    "«غياب جماعي» من جديد.", [])
                return
            parts = str(data).split(":")
            confirmed = False
            try:
                if parts[1] == "confirm":
                    _tag, _c, which, number_text = parts
                    confirmed = True
                elif parts[1] == "skip":
                    number = int(parts[2])
                    if number != state["queue"][0]:
                        raise ValueError
                    state["queue"].pop(0)
                    emp = self.data.employees[number - NUMBER_BASE]
                    state["skipped"].append(
                        "%d %s (أبقى المشرف دخوله كما هو)"
                        % (number, emp["name"]))
                    self._bulk_absent_next(chat_id, state)
                    return
                else:
                    _tag, which, number_text = parts
                number = int(number_text)
            except Exception:
                which, number = "", 0
            if which not in ("morning", "evening") or \
                    number != state["queue"][0]:
                self.edit_inline(
                    chat_id, message_id,
                    "انتهت هذه الرسالة، لم يُسجل شيء. افتح "
                    "«غياب جماعي» من جديد.", [])
                return
            self._bulk_absent_choose(chat_id, state, which,
                                     time_text,
                                     confirmed=confirmed)
            return
        if str(data).startswith("noexit:"):
            self.handle_noexit_callback(chat_id, data, callback_id,
                                        message_id, time_text)
            return
        if str(data).startswith("absent:"):
            self.handle_absent_callback(chat_id, data, callback_id,
                                        message_id, time_text)
            return
        if str(data).startswith("names:"):
            # التحضير بالأسماء: تحقق الصلاحية أولاً، وجواب دائماً
            alert = ""
            if chat_id not in self.settings.get("supervisors", []) \
                    and not self.is_manager(chat_id):
                alert = "هذا بوت المشرفين فقط."
            elif not self.has_names(chat_id):
                alert = "التحضير بالأسماء بصلاحية المدير فقط."
            if data == "names:cancel":
                alert = ""  # إغلاق الرسالة لا يحتاج صلاحية
            self.answer_callback(callback_id, alert)
            state = self.states.get(chat_id)
            if message_id is None and state:
                message_id = state.get("message_id")
            if data == "names:cancel":
                # الإلغاء يعمل دائماً ولو ضاعت الحالة بإعادة تشغيل
                # البرنامج أو تحديثه والرسالة مفتوحة، فلا يبقى زر ميت
                if state and state.get("step") == "names_pick":
                    self.states.pop(chat_id, None)
                self.edit_inline(
                    chat_id, message_id,
                    "أُلغي التحضير بالأسماء، لم يُسجل شيء.", [])
                return
            if alert:
                return
            if not state or state.get("step") != "names_pick":
                self.edit_inline(
                    chat_id, message_id,
                    "انتهت هذه الرسالة، لم يُسجل شيء. "
                    "افتح الأسماء من جديد.", [])
                return
            if data.startswith("names:t:"):
                number = int(data.rsplit(":", 1)[1])
                if number in state["selected"]:
                    state["selected"].remove(number)
                elif number in [n for _, n, _nm, _sh
                                in state["candidates"]]:
                    state["selected"].append(number)
                self.edit_inline(chat_id, message_id,
                                 self.names_text(state),
                                 self.names_keyboard(state))
            elif data.startswith("names:page:"):
                state["page"] = int(data.rsplit(":", 1)[1])
                self.edit_inline(chat_id, message_id,
                                 self.names_text(state),
                                 self.names_keyboard(state))
            elif data.startswith("names:shift:"):
                value = int(data.rsplit(":", 1)[1])
                state["shift_filter"] = value
                state["candidates"] = [
                    c for c in state.get("all_candidates", [])
                    if c[3] == value]
                state["page"] = 0
                self.edit_inline(chat_id, message_id,
                                 self.names_text(state),
                                 self.names_keyboard(state))
            elif data == "names:back":
                self.edit_inline(chat_id, message_id,
                                 self.names_shift_text(state),
                                 self.names_shift_keyboard(state))
            elif data.startswith("names:setshift:"):
                value = int(data.rsplit(":", 1)[1])
                pending = state.get("shift_pending") or []
                if pending:
                    idx, number, name, _sh = pending.pop(0)
                    supervisor = self.sup_name(chat_id)
                    if self.data.shift_of(idx) is None:
                        self.assign_shift(idx, value, by=supervisor)
                    self.data.log(
                        "اعتماد شفت رقم %d — %s: %s"
                        % (number, name,
                           self.data.shift_name(value)),
                        source="البوت — %s" % supervisor)
                    self.on_change()
                self.ask_names_shift(chat_id, state, message_id)
            elif data == "names:done":
                unset = [c for c in state.get("all_candidates", [])
                         if c[3] == 0 and c[1] in state["selected"]]
                if state["kind"] == "in" and unset:
                    state["shift_pending"] = unset
                    state["done_time"] = time_text
                    self.ask_names_shift(chat_id, state, message_id)
                else:
                    self.finish_names(chat_id, state, message_id,
                                      time_text)
            return
        self.answer_callback(callback_id)
        if chat_id not in self.settings.setdefault("supervisors", []):
            self.send(chat_id, "هذا بوت كشف الأجانب للمشرفين فقط.\n"
                               "أرسل كود المشرفين للربط.")
            return
        if data == "home":
            self.states.pop(chat_id, None)
            self.send(chat_id, "كل التحضير في «📱 صفحة الحضور» داخل تلقرام، "
                      "اضغط زرها في الكيبورد:",
                      buttons=self.main_buttons(chat_id))
        elif data in ("mode:today", "mode:day"):
            mode = data.split(":", 1)[1]
            self.states[chat_id] = {"mode": mode}
            label = "التحضير اليومي" if mode == "today" else "تحضير يوم معين"
            self.send(chat_id, "%s: أرسل رقم العامل فقط." % label,
                      buttons=[[("🏠 القائمة الرئيسية", "home")]])
        elif data == "list":
            self.handle(chat_id, "قائمة")
        elif data == "summary":
            self.handle(chat_id, "ملخص")
        elif data.startswith("status:"):
            self.handle(chat_id, str(int(data.split(":", 1)[1]) + 1))
        elif data == "day:today":
            self.handle(chat_id, "اليوم", time_text=time_text)
        elif data.startswith("day:"):
            self.handle(chat_id, data.split(":", 1)[1])

    @staticmethod
    def _esc(text):
        return (str(text).replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;"))

    @staticmethod
    def _time_ar(time_text):
        """09:04 تصبح 9:04 صباحاً، و18:10 تصبح 6:10 مغرباً."""
        return arabic_clock(time_text)

    def _today_label(self):
        today = self._today()
        weekdays = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس",
                    "الجمعة", "السبت", "الأحد"]
        return "%s %d/%d" % (weekdays[today.weekday()], today.day,
                             today.month)


    def _apply_violation(self, chat_id, state, note, time_text):
        supervisor = self.sup_name(chat_id)
        try:
            record = self.data.add_violation(
                state["idx"], state["day"], state["kind"], note,
                amount=state.get("amount"), by=supervisor,
                source="البوت — %s" % supervisor,
                date=period_date(self.data.year, self.data.month,
                                 state["day"]),
                time_text=time_text)
        except SaveError:
            self.states.pop(chat_id, None)
            self.send(chat_id,
                      "⚠️ لم يُحفظ، أعد الإرسال. لم يُسجل شيء.",
                      buttons=self.main_buttons(chat_id))
            return
        self.states.pop(chat_id, None)
        if record is None:
            self.send(chat_id,
                      "⚠️ لم يُسجل: الملاحظة إلزامية والمبلغ "
                      "للخصم يجب أن يكون صحيحاً.",
                      buttons=self.main_buttons(chat_id))
            return
        self.on_change()
        self.send(chat_id,
                  "سُجّل: %s ✓" % violation_text(
                      state["number"], state["name"], record),
                  buttons=self.main_buttons(chat_id))

    def violations_text(self):
        today = self._today()
        today_lines, _t = self.data.violations_report(day=today.day)
        month_lines, total = self.data.violations_report()
        lines = ["📋 تقارير المخالفات — %s" % self._today_label(),
                 "اليوم: %d" % len(today_lines)]
        lines += today_lines or ["لا مخالفات اليوم"]
        lines.append("━━━━━━━━━━━━")
        lines.append("الشهر كاملاً: %d" % len(month_lines))
        lines += month_lines or ["لا مخالفات هذا الشهر"]
        lines.append("مجموع خصميات الشهر: %s ريال"
                     % amount_text(total))
        return "\n".join(lines)

    def _shift_sort_key(self, idx):
        """ترتيب الشفتات: بداية أول فترة ثم الاسم، وبلا شفت أخيراً."""
        d = self.data.shift_def(self.data.shift_of(idx))
        return ((d["periods"][0][0], d["name"], emp_number(idx))
                if d else (10 ** 9, "", emp_number(idx)))

    def missing_text(self):
        """الشكل د: اقتباس لكل قسم، لم يدخلوا بعد / دخلوا ولم يكتمل."""
        day = self._today().day
        now = self._now()
        now_min = now.hour * 60 + now.minute
        not_in, incomplete, total = [], [], 0
        for i, emp in enumerate(self.data.employees):
            if not emp.get("name", "").strip():
                continue
            total += 1
            status = emp.get("days", {}).get(str(day), "")
            punches = emp.get("punches", {}).get(str(day), {})
            entered = punches.get("in2") or punches.get("in1")
            absences = shift_absences_of(emp, day)
            if status == "حاضر":
                continue
            if entered or status == "نصف دوام" or (
                    "morning" in absences and "evening" not in absences
                    and not entered):
                line = "%d %s — %s" % (emp_number(i),
                                        self._esc(emp["name"]),
                                        self.data.day_shift_label(i, day))
                if entered:
                    line += "، دخل %s" % self._time_ar(entered)
                absence_note = shift_absence_text(emp, day)
                if absence_note:
                    line += "، " + absence_note
                    if "morning" in absences and \
                            "evening" not in absences and not entered:
                        line += "، بانتظار دخول العصرية"
                incomplete.append((self._shift_sort_key(i), line))
            elif not status:
                if today_exception_of(emp, day) and now_min < \
                        self.data.effective_periods(emp, day)[0][0]:
                    continue  # قبل بداية دوامه: لا يظهر لم يدخل
                not_in.append((self._shift_sort_key(i),
                               "%d %s — %s" % (
                                   emp_number(i),
                                   self._esc(emp["name"]),
                                   self.data.day_shift_label(i, day))))
        lines = ["<b>لم يُحضّروا اليوم</b> — %s" % self._today_label()]
        if not not_in and not incomplete:
            lines.append("حُضّر جميع العمال اليوم")
            return "\n".join(lines)
        lines.append("المتبقي %d من %d" % (len(not_in) + len(incomplete),
                                            total))
        if not_in:
            lines.append("<blockquote><b>لم يدخلوا بعد</b>\n%s</blockquote>"
                         % "\n".join(x[1] for x in sorted(not_in)))
        if incomplete:
            lines.append(
                "<blockquote><b>دخلوا ولم يكتمل حضورهم</b>\n%s</blockquote>"
                % "\n".join(x[1] for x in sorted(incomplete)))
        return "\n".join(lines)

    def no_exit_text(self):
        """الشكل 3: مجموعات بموعد الخروج المتوقع. قبل 6 فجراً
        يعرض عمال أمس الذين دخلوا ولم يخرجوا بتاريخ أمس،
        وخروجهم يُسجل على أمس، وبعدها يعرض اليوم الحالي."""
        now = self._now()
        date = now.date()
        if now.hour < 6:
            date -= datetime.timedelta(days=1)
        day = date.day
        groups = {}
        for i, emp in enumerate(self.data.employees_for_date(date)):
            if not emp.get("name", "").strip():
                continue
            punches = emp.get("punches", {}).get(str(day), {})
            events = Data._punch_events(punches)
            if not events or events[-1][0] != "in":
                continue
            periods = self.data.effective_periods(emp, day)
            _slots, _late, _complete, _inside, event_periods = \
                self.data._assign_events(events, periods)
            period = event_periods[-1] if event_periods else 0
            end_min = periods[min(period, len(periods) - 1)][1]
            entered = events[-1][1]
            late = bool(punches.get("late1") or punches.get("late2"))
            line = "%d %s — دخل %s%s" % (
                emp_number(i), self._esc(emp["name"]),
                self._time_ar(entered), " متأخراً" if late else "")
            groups.setdefault(end_min, []).append(line)
        weekdays = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس",
                    "الجمعة", "السبت", "الأحد"]
        lines = ["<b>من لم يخرج</b> — %s %d/%d"
                 % (weekdays[date.weekday()], date.day, date.month)]
        if not groups:
            lines.append("لا عمال داخلين الآن")
            return "\n".join(lines)
        for end_min in sorted(groups):
            end_text = "%02d:%02d" % (end_min // 60, end_min % 60)
            lines.append(
                "<blockquote><b>يخرجون %s</b>\n%s</blockquote>"
                % (arabic_clock(end_text),
                   "\n".join(groups[end_min])))
        return "\n".join(lines)

    def summary_text(self, today=None, now=None):
        today = today or self._today()
        now = now or self._now()
        day = today.day
        days = period_days(self.data.year, self.data.month)
        if day not in days:
            return "اليوم خارج فترة الكشف المفتوحة (%d/%d)." % (
                self.data.month, self.data.year)
        counts = {"حاضر": 0, "نصف دوام": 0, "غائب": 0, "إجازة": 0}
        shift_absent = {"morning": 0, "evening": 0}
        missing, late_list, no_exit = [], [], []
        for i, emp in enumerate(self.data.employees):
            if not emp.get("name", "").strip():
                continue
            status = emp.get("days", {}).get(str(day), "")
            absences = shift_absences_of(emp, day)
            for which in absences:
                shift_absent[which] += 1
            if status == "غائب" and len(absences) == 1:
                pass  # غياب شفت واحد لا يُحسب غياباً كاملاً
            elif status in counts:
                counts[status] += 1
            elif not status:
                if today_exception_of(emp, day) and (
                        now.hour * 60 + now.minute
                        < self.data.effective_periods(emp, day)[0][0]):
                    pass  # قبل بداية دوامه: لا يظهر لم يُحضّر
                else:
                    missing.append((i, emp))
            punches = emp.get("punches", {}).get(str(day), {})
            late_min = (punches.get("late1_min", 0) or 0) + \
                (punches.get("late2_min", 0) or 0)
            if late_min or status == "تأخير":
                late_list.append((i, emp, late_min))
            events = Data._punch_events(punches)
            if events and events[-1][0] == "in":
                no_exit.append((i, emp, events[-1][1]))
        weekdays = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس",
                    "الجمعة", "السبت", "الأحد"]
        lines = ["ملخص اليوم — %s %d/%d" % (
                     weekdays[today.weekday()], day, today.month),
                 "حاضر كامل %d • نصف دوام %d" % (
                     counts["حاضر"], counts["نصف دوام"]),
                 "غائب %d • لم يُحضّر %d%s" % (
                     counts["غائب"], len(missing),
                     " • إجازة %d" % counts["إجازة"]
                     if counts["إجازة"] else "")]
        if shift_absent["morning"] or shift_absent["evening"]:
            lines.append("غياب شفت: صباحي %d • مسائي %d"
                         % (shift_absent["morning"],
                            shift_absent["evening"]))
        if late_list:
            lines.append("متأخرون %d، مجموع التأخير %d دقيقة" % (
                len(late_list), sum(m for _, _, m in late_list)))
        else:
            lines.append("لا متأخرين اليوم")
        if late_list or missing or no_exit:
            lines.append("━━━━━━━━━━━━")
        if late_list:
            lines.append("المتأخرون:")
            lines += ["%d %s — تأخير %d دقيقة" % (
                emp_number(i), emp["name"], m) for i, emp, m in late_list]
        if missing:
            lines.append("لم يُحضّروا:")
            lines += ["%d %s — %s" % (
                emp_number(i), emp["name"],
                self.data.day_shift_label(i, day))
                for i, emp in sorted(
                    missing,
                    key=lambda x: self._shift_sort_key(x[0]))]
        if no_exit:
            lines.append("لم يخرجوا بعد:")
            lines += ["%d %s — دخل %s" % (
                emp_number(i), emp["name"], arabic_clock(t))
                for i, emp, t in no_exit]
        day_notes = self._webapp_day_notes(today.isoformat())
        if day_notes:
            lines.append("━━━━━━━━━━━━")
            lines.append("ملاحظات اليوم:")
            lines += ["- %s — %s" % (item["text"], item["by"])
                      for item in day_notes]
        return chr(10).join(lines)


# ---------------------------------------------------------------------------
# الواجهة: شاشة واحدة، الكشف الشهري كاملاً، اضغط الخلية فيُسجل
# ---------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("كشف تحضير — الإصدار الثاني — الأجانب (المبسط) — نسخة %s" % EDITION2_VERSION)
        self.geometry("1250x720")
        self.data = Data()
        self.bot = Bot(self.data, self._bot_changed)
        self.mode = tk.StringVar(value="حاضر")
        self.official = True  # الكشف الرسمي صغير، والتفاصيل خلفه بزر
        self.ROW_H, self.DAY_W = 28, 36
        self.search_var = tk.StringVar()
        self.cells = {}      # (row_idx, day) -> label
        self.row_frames = []
        self._build()
        self._install_copy_paste()
        self.refresh_grid()
        # افتح على جهة الرقم والاسم (يمين الكشف) لا على آخر الأيام
        self.after_idle(lambda: self.canvas.xview_moveto(1.0))
        self.after(50 if not self.bot.queue.empty() else 300,
                   self._drain_bot_queue)
        if self.bot.settings.get("token"):
            if self.bot.start():
                self.bot_status.set("البوت يعمل")
            else:
                self.bot_status.set(
                    "نسخة بوت أخرى تعمل، سيبدأ هذا وحده عند خروجها")
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self._cloud_queue = queue.Queue()
        self._cloud_sync = None
        self._cloud_lock = threading.Lock()
        self._cloud_busy = False
        self._cloud_dirty = False
        self._cloud_suppress = False
        self.data.on_save = self._cloud_after_save
        self.after(1000, self._drain_cloud_queue)
        self._update_queue = queue.Queue()
        self.after(2000, self._check_update)
        self.after(1000, self._drain_update_queue)

    # ---- التحديث التلقائي من GitHub: يفحص version.txt، ينزّل النسخة
    # الجديدة، يتحقق منها، يستبدل ملف البرنامج وحده (لا يمس البيانات
    # ولا إعدادات البوت ولا الشفتات) ثم يعيد التشغيل ----
    def _check_update(self):
        # لا تراكم خيوط: فحص واحد جارٍ يكفي ولو بطؤت الشبكة
        if not getattr(self, "_update_busy", False):
            self._update_busy = True
            threading.Thread(target=self._update_worker,
                             daemon=True).start()
        self.after(2000, self._check_update)

    def _update_worker(self):
        try:
            self._update_worker_inner()
        finally:
            self._update_busy = False

    def _update_worker_inner(self):
        # حل جذري: نسأل كل المصادر ونأخذ أعلى نسخة، فلا يخدعنا
        # تخزين مؤقت قديم عند مصدر واحد
        def parts(v):
            return tuple(int(x) for x in str(v).split(".") if x.isdigit())

        def fetch(base, name):
            request = urllib.request.Request(
                base + name + "?t=%d" % int(
                    datetime.datetime.now().timestamp()),
                headers={"User-Agent": "attendance-edition2",
                         "Cache-Control": "no-cache",
                         "Pragma": "no-cache"})
            with urllib.request.urlopen(request, timeout=5) as resp:
                return resp.read()

        best = None
        errors = []
        results = []

        def probe(base):
            try:
                results.append((fetch(base, "version.txt").decode(
                    "utf-8").strip(), base))
            except Exception as exc:
                errors.append(str(exc))

        def probe_api():
            # الفحص اليدوي يسأل GitHub مباشرة بلا تخزين مؤقت
            try:
                request = urllib.request.Request(
                    "https://api.github.com/repos/zozoaooc/"
                    "attendance-edition2-updates/contents/version.txt",
                    headers={"User-Agent": "attendance-edition2",
                             "Accept": "application/vnd.github.raw"})
                with urllib.request.urlopen(request, timeout=5) as resp:
                    results.append((resp.read().decode(
                        "utf-8").strip(), UPDATE_SOURCES[0]))
            except Exception as exc:
                errors.append(str(exc))

        threads = [threading.Thread(target=probe, args=(base,),
                                     daemon=True)
                   for base in UPDATE_SOURCES]
        if getattr(self, "_update_manual", False):
            threads.append(threading.Thread(target=probe_api,
                                            daemon=True))
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        for remote, base in results:
            if best is None or parts(remote) > parts(best[0]):
                best = (remote, base)
        if best is None:
            self._update_queue.put(("error", "؛ ".join(errors)))
            return
        remote, base = best
        if parts(remote) <= parts(EDITION2_VERSION):
            self._update_queue.put(("uptodate", remote))
            return
        for candidate in [base] + [b for b in UPDATE_SOURCES if b != base]:
            try:
                code = fetch(candidate, "attendance_sheet_2.py")
                text = code.decode("utf-8")
                if 'EDITION2_VERSION = "%s"' % remote not in text:
                    continue
                compile(text, "attendance_sheet_2.py", "exec")
                self._update_queue.put((remote, code))
                return
            except Exception as exc:
                errors.append(str(exc))
        self._update_queue.put(("error", "؛ ".join(errors)))

    def _drain_update_queue(self):
        try:
            remote, code = self._update_queue.get_nowait()
        except queue.Empty:
            self.after(1000, self._drain_update_queue)
            return
        if remote == "uptodate":
            if getattr(self, "_update_manual", False):
                self.bot_status.set(
                    "نسختك %s، وأحدث نسخة على GitHub %s ✓"
                    % (EDITION2_VERSION, code))
                messagebox.showinfo(
                    "فحص التحديث",
                    "نسختك %s\nأحدث نسخة على GitHub %s"
                    % (EDITION2_VERSION, code))
                self._update_manual = False
            self.after(1000, self._drain_update_queue)
            return
        if remote == "error":
            if getattr(self, "_update_manual", False):
                self.bot_status.set("تعذر فحص التحديث: %s" % code)
                messagebox.showwarning(
                    "فحص التحديث", "تعذر فحص التحديث:\n%s" % code)
                self._update_manual = False
            self.after(1000, self._drain_update_queue)
            return
        try:
            self.data.save()
            target = os.path.abspath(__file__)
            fd, temp = tempfile.mkstemp(
                prefix="attendance_sheet_2.", suffix=".new",
                dir=os.path.dirname(target))
            with os.fdopen(fd, "wb") as fh:
                fh.write(code)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp, target)
            self.data.log("تحديث تلقائي من GitHub إلى نسخة %s" % remote)
            self.bot_status.set("وصل تحديث %s، إعادة التشغيل..." % remote)
            self.update_idletasks()
            exe = (sys.executable or shutil.which("pythonw")
                   or shutil.which("python"))
            try:
                subprocess.Popen([exe, target],
                                 cwd=os.path.dirname(target))
            except Exception:
                try:
                    os.startfile(target)  # ويندوز: فتح بالبرنامج المرتبط
                except Exception:
                    self.bot_status.set(
                        "تم التحديث إلى %s ✓ أغلق البرنامج وافتحه من جديد"
                        % remote)
                    self.after(1000, self._drain_update_queue)
                    return
            self.destroy()
        except Exception as exc:
            self.bot_status.set("تعذر التحديث التلقائي: %s" % exc)
            self.data.log("تعذر التحديث التلقائي: %r" % (exc,))
            self.after(1000, self._drain_update_queue)

    # ---- المزامنة السحابية (Supabase): كلمة المرور لا تُحفظ أبداً،
    # الدفع مشروط برقم النسخة، وقبل أي استبدال نسخة احتياطية ----
    def _cloud_settings(self):
        try:
            with open(CLOUD_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _cloud_save_settings(self, settings):
        settings = {k: v for k, v in settings.items()
                    if k != "password"}  # لا تُحفظ كلمة المرور أبداً
        _atomic_write_json(CLOUD_FILE, settings, indent=2)

    def _cloud_status_text(self):
        st = self._cloud_settings()
        logged = "مسجل الدخول ✓" if self._cloud_sync and \
            self._cloud_sync.access_token else "غير مسجل"
        return ("الحالة: %s — نسخة السحابة المعروفة: %s — آخر مزامنة: %s"
                % (logged, st.get("version", 0),
                   st.get("last_sync", "لا يوجد")))

    def _cloud_after_save(self):
        # دفع تلقائي بعد كل حفظ ما دام مسجلاً؛ دون نت يُحفظ معلّقاً
        if self._cloud_suppress or not self._cloud_sync or \
                not self._cloud_sync.access_token:
            return
        with self._cloud_lock:
            if self._cloud_busy:
                self._cloud_dirty = True
                return
            self._cloud_busy = True
        threading.Thread(target=self._cloud_push_worker,
                         args=(False,), daemon=True).start()

    def _cloud_push_worker(self, manual, force=False):
        try:
            settings = self._cloud_settings()
            expected = int(settings.get("version", 0) or 0)
            if force:
                remote = self._cloud_sync.pull()
                expected = int(remote["version"]) if remote else 0
            payload = cloud_collect()
            queue_file = PendingQueue(CLOUD_PENDING_FILE)
            version = queue_file.push_or_queue(
                self._cloud_sync, payload, expected, "pc")
            if version is None:
                self._cloud_queue.put(
                    ("info", "لا نت الآن: حُفظ الدفع معلّقاً ويُرفع "
                             "عند عودة النت."))
            else:
                settings["version"] = version
                settings["last_sync"] = datetime.datetime.now(
                ).strftime("%Y-%m-%d %H:%M:%S")
                self._cloud_save_settings(settings)
                self._cloud_queue.put(
                    ("ok", "دُفع إلى السحابة ✓ النسخة %d" % version))
        except ConflictError as exc:
            self._cloud_queue.put(("conflict", exc))
        except Exception as exc:
            self._cloud_queue.put(("error", "تعذر الدفع: %s" % exc))
        finally:
            rerun = False
            with self._cloud_lock:
                self._cloud_busy = False
                if self._cloud_dirty and not manual:
                    self._cloud_dirty = False
                    self._cloud_busy = True
                    rerun = True
            if rerun:
                threading.Thread(target=self._cloud_push_worker,
                                 args=(False,), daemon=True).start()

    def _cloud_pull_worker(self):
        try:
            remote = self._cloud_sync.pull()
            if not remote:
                self._cloud_queue.put(
                    ("info", "السحابة فارغة بعد: ادفع أولاً من هذا الجهاز."))
                return
            backup = cloud_apply(remote["data"])
            # سحب صريح بأمر المستخدم: لا يعارضه حارس المسح
            self.data._good_sheet2 = None
            self.data._good_extra_count = 0
            self.data._file_stamp = None
            settings = self._cloud_settings()
            settings["version"] = int(remote["version"])
            settings["last_sync"] = datetime.datetime.now(
            ).strftime("%Y-%m-%d %H:%M:%S")
            self._cloud_save_settings(settings)
            self._cloud_queue.put(
                ("pulled", "سُحب من السحابة ✓ النسخة %d — نسختك المحلية "
                           "قبل الاستبدال محفوظة في:\n%s"
                 % (remote["version"], backup)))
        except Exception as exc:
            self._cloud_queue.put(("error", "تعذر السحب: %s" % exc))

    def _drain_cloud_queue(self):
        try:
            kind, value = self._cloud_queue.get_nowait()
        except queue.Empty:
            self.after(1000, self._drain_cloud_queue)
            return
        if kind == "conflict":
            self._cloud_conflict_dialog(value)
        elif kind == "pulled":
            self._cloud_suppress = True
            try:
                self.data.switch(self.data.year, self.data.month)
            finally:
                self._cloud_suppress = False
            self.refresh_grid()
            threading.Thread(
                target=self.bot.notify_existing_no_shift,
                daemon=True).start()
            self.bot_status.set(value)
            messagebox.showinfo("المزامنة السحابية", value)
            self.data.log("سحب من السحابة")
        elif kind == "ok":
            self.bot_status.set(value)
            self.data.log(value)
        elif kind == "error":
            self.bot_status.set(value)
            messagebox.showwarning("المزامنة السحابية", value)
        else:
            self.bot_status.set(value)
        self.after(1000, self._drain_cloud_queue)

    def _cloud_conflict_dialog(self, exc):
        # اختيار يدوي صريح فقط، ولا اختيار تلقائي أبداً
        remote_v = exc.remote.get("version") if exc.remote else "؟"
        answer = messagebox.askyesnocancel(
            "تعارض مزامنة — لم يُدهس شيء",
            "السحابة أحدث (النسخة %s) من نسختك المعروفة، فلم يُكتب "
            "فوقها شيء، ونسختك المحلية محفوظة احتياطياً في:\n%s\n\n"
            "نعم = أخذ نسخة السحابة (مع نسخة احتياطية من المحلي)\n"
            "لا = دفع المحلي فوق السحابة\n"
            "إلغاء = لا شيء الآن" % (remote_v, exc.backup_path or ""))
        if answer is True:
            if messagebox.askyesno(
                    "تأكيد أخذ السحابة",
                    "سيُستبدل المحلي بنسخة السحابة بعد حفظ نسخة "
                    "احتياطية بتاريخها. متأكد؟"):
                threading.Thread(target=self._cloud_pull_worker,
                                 daemon=True).start()
        elif answer is False:
            if messagebox.askyesno(
                    "تأكيد دفع المحلي",
                    "ستُكتب بيانات هذا الجهاز فوق نسخة السحابة "
                    "الأحدث. هذا اختيارك الصريح. متأكد؟") and \
                    messagebox.askyesno(
                    "تأكيد ثانٍ",
                    "تأكيد أخير: دفع المحلي فوق السحابة؟"):
                threading.Thread(target=self._cloud_push_worker,
                                 args=(True, True), daemon=True).start()

    def _cloud_window(self):
        win = self._single_window("cloud")
        if win is None:
            return
        win.title("☁️ المزامنة السحابية")
        win.geometry("560x520")
        settings = self._cloud_settings()
        tk.Label(win, text="مزامنة الكمبيوتر ولوحة الجوال على نفس البيانات",
                 font=("Segoe UI", 13, "bold")).pack(pady=10)
        fields = {}
        for label, key, default, secret in (
                ("رابط المشروع", "url", CLOUD_URL, False),
                ("المفتاح العام anon", "anon_key",
                 "sb_publishable_k5Ov782Q3-QAdtV3c0YVzQ_3woUaoa0", False),
                ("البريد", "email", "", False),
                ("كلمة المرور (لا تُحفظ أبداً)", "password", "", True)):
            tk.Label(win, text=label, font=("Segoe UI", 11)).pack(
                anchor="e", padx=16)
            entry = tk.Entry(win, font=("Segoe UI", 12), width=52,
                             show="*" if secret else "")
            entry.insert(0, settings.get(key, "") or default)
            entry.pack(padx=16, pady=3)
            fields[key] = entry
        status = tk.Label(win, text=self._cloud_status_text(),
                          font=("Segoe UI", 11, "bold"), fg="#0F766E",
                          wraplength=520)
        status.pack(pady=8)

        def refresh_status():
            status.config(text=self._cloud_status_text())

        def login():
            url = fields["url"].get().strip() or CLOUD_URL
            anon = fields["anon_key"].get().strip()
            email = fields["email"].get().strip()
            password = fields["password"].get()
            if not anon or not email or not password:
                messagebox.showwarning(
                    "المزامنة السحابية",
                    "أدخل المفتاح العام والبريد وكلمة المرور.")
                return
            saved = self._cloud_settings()
            saved.update({"url": url, "anon_key": anon, "email": email})
            self._cloud_save_settings(saved)
            sync = CloudSync(url, anon, backup_dir=script_dir())

            def worker():
                try:
                    sync.login(email, password)
                    self._cloud_sync = sync
                    # رفع أي معلّق من انقطاع نت سابق
                    try:
                        version = PendingQueue(
                            CLOUD_PENDING_FILE).flush(sync)
                        if version:
                            st = self._cloud_settings()
                            st["version"] = version
                            st["last_sync"] = datetime.datetime.now(
                            ).strftime("%Y-%m-%d %H:%M:%S")
                            self._cloud_save_settings(st)
                    except ConflictError as exc:
                        self._cloud_queue.put(("conflict", exc))
                    self._cloud_queue.put(
                        ("info", "سُجل الدخول إلى السحابة ✓"))
                except Exception as exc:
                    self._cloud_queue.put(
                        ("error", "تعذر تسجيل الدخول: %s" % exc))
            fields["password"].delete(0, "end")
            threading.Thread(target=worker, daemon=True).start()
            win.after(1500, refresh_status)

        def need_login():
            if not self._cloud_sync or not self._cloud_sync.access_token:
                messagebox.showwarning("المزامنة السحابية",
                                       "سجّل الدخول أولاً.")
                return True
            return False

        def pull():
            if need_login():
                return
            if messagebox.askyesno(
                    "سحب من السحابة",
                    "سيُستبدل المحلي بنسخة السحابة، وقبلها تُحفظ "
                    "نسخة احتياطية بتاريخها. متابعة؟"):
                threading.Thread(target=self._cloud_pull_worker,
                                 daemon=True).start()
                win.after(1500, refresh_status)

        def push():
            if need_login():
                return
            self.data.save()
            threading.Thread(target=self._cloud_push_worker,
                             args=(True,), daemon=True).start()
            win.after(1500, refresh_status)

        row = tk.Frame(win)
        row.pack(pady=8)
        for text, command in (("تسجيل دخول", login),
                              ("سحب من السحابة", pull),
                              ("دفع إلى السحابة", push)):
            tk.Button(row, text=text, command=command,
                      font=("Segoe UI", 12, "bold")).pack(
                          side="right", padx=6)
        tk.Label(win, text="بعد تسجيل الدخول يُدفع تلقائياً بعد كل حفظ، "
                           "وعند انقطاع النت يُحفظ معلّقاً. لا يُرفع "
                           "توكن البوت ولا كلمة المرور أبداً.",
                 font=("Segoe UI", 10), fg="#6B7280",
                 wraplength=520).pack(pady=6)

    def _build(self):
        top = tk.Frame(self, bg="#0F766E")
        top.pack(fill="x")
        tk.Label(top, text="كشف الأجانب — الإصدار الثاني",
                 font=("Segoe UI", 16, "bold"), bg="#0F766E", fg="white"
                 ).pack(side="right", padx=12, pady=8)
        self.period_label = tk.Label(top, font=("Segoe UI", 13, "bold"),
                                     bg="#0F766E", fg="#FDE68A")
        self.period_label.pack(side="right", padx=8)
        buttons = tk.Frame(self, bg="#0F766E")
        buttons.pack(fill="x")
        tk.Button(buttons, text="الشهر السابق", command=lambda: self._shift(-1)
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="الشهر التالي", command=lambda: self._shift(1)
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="المشرفون", command=self._supervisors_window
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="إعدادات البوت", command=self._bot_settings
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="☁️ المزامنة السحابية",
                  command=self._cloud_window
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="تصفية عامل", command=self._settle_dialog
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="إزالة من الكشف",
                  command=self._remove_dialog
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="قائمة المزالين",
                  command=self._removed_window
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="خانة التصفية", command=self._settled_window
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="إضافة عامل", command=self._add_worker
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="الشفتات", command=self._shifts_window
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="تعديل / تحريك عامل", command=self._edit_dialog
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="حفظ Excel", command=self._save_excel
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="حفظ PDF", command=self._save_pdf
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="🔄 تحديث", command=self._refresh_all
                   ).pack(side="right", padx=3, pady=4)
        self.view_button = tk.Button(
            buttons, text="تفاصيل التحضير", command=self._details_window)
        self.view_button.pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="مسح تفاصيل الشهر",
                  command=self._clear_month).pack(
                      side="right", padx=3, pady=4)
        tk.Button(buttons, text="فحص التحديث", command=self._manual_update
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="ترتيب العمال", command=self._compact_workers
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="السجل", command=self._log_window
                   ).pack(side="right", padx=3, pady=4)
        tk.Button(buttons, text="طباعة", command=self._print_pdf
                   ).pack(side="right", padx=3, pady=4)

        bar = tk.Frame(self)
        bar.pack(fill="x", padx=8, pady=6)
        tk.Label(bar, text="الدليل: ✓ حاضر كامل | ½ نصف دوام | "
                           "× غائب | أزرق = إجازة | برتقالي = متأخر",
                 font=("Segoe UI", 11, "bold"), fg="#065F46").pack(
                     side="right", padx=10)
        tk.Label(bar, text="اختر الحالة ثم اضغط خلية العامل:",
                 font=("Segoe UI", 12, "bold")).pack(side="right", padx=6)
        for status in STATUSES + ["مسح"]:
            tk.Radiobutton(bar, text=status, value=status,
                           variable=self.mode, font=("Segoe UI", 12),
                           indicatoron=False, padx=12, pady=5,
                           bg=STATUS_BG.get(status, "#F3F4F6"),
                           selectcolor="#0F766E"
                           ).pack(side="right", padx=3)
        tk.Label(bar, text="بحث:", font=("Segoe UI", 12)).pack(
            side="left", padx=(10, 2))
        search = tk.Entry(bar, textvariable=self.search_var, width=22,
                          font=("Segoe UI", 12))
        search.pack(side="left")
        self.search_var.trace_add("write", lambda *_: self.refresh_grid())

        self.summary_label = tk.Label(self, font=("Segoe UI", 12, "bold"),
                                      fg="#0F766E")
        self.summary_label.pack(fill="x", padx=10)
        self.bot_status = tk.StringVar(value="البوت متوقف — ضع التوكن من إعدادات البوت")
        tk.Label(self, textvariable=self.bot_status,
                 font=("Segoe UI", 11), fg="#6B7280").pack(fill="x", padx=10)

        outer = tk.Frame(self)
        outer.pack(fill="both", expand=True, padx=6, pady=4)
        self.canvas = tk.Canvas(outer, highlightthickness=0, bg="white")
        self.vbar = ttk.Scrollbar(outer, orient="vertical",
                                  command=self._yview)
        hbar = ttk.Scrollbar(outer, orient="horizontal",
                             command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.vbar.set,
                              xscrollcommand=hbar.set)
        self.vbar.pack(side="right", fill="y")
        hbar.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Button-1>", self._canvas_click)
        self.canvas.bind("<Configure>", lambda e: self._draw_visible())
        self.canvas.bind_all("<MouseWheel>", self._wheel)

    def _install_copy_paste(self):
        """نسخ ولصق وتحديد الكل في كل خانات الكتابة: زر أيمن،
        وCtrl+C/V/A/X بالمفتاح الفيزيائي حتى مع لوحة عربية."""
        def menu(event):
            widget = event.widget
            popup = tk.Menu(widget, tearoff=0)
            popup.add_command(label="نسخ",
                              command=lambda: widget.event_generate("<<Copy>>"))
            popup.add_command(label="لصق",
                              command=lambda: widget.event_generate("<<Paste>>"))
            popup.add_command(label="قص",
                              command=lambda: widget.event_generate("<<Cut>>"))
            popup.add_command(label="تحديد الكل",
                              command=lambda: self._select_all(widget))
            popup.tk_popup(event.x_root, event.y_root)
            return "break"

        for cls in ("Entry", "TEntry", "Text", "TCombobox"):
            self.bind_class(cls, "<Button-3>", menu)
        self.bind_all("<Control-KeyPress>", self._ctrl_key)

    def _select_all(self, widget):
        try:
            widget.select_range(0, "end")
            widget.icursor("end")
        except Exception:
            try:
                widget.tag_add("sel", "1.0", "end")
            except Exception:
                pass
        widget.focus_set()
        return "break"

    def _ctrl_key(self, event):
        # أكواد المفاتيح الفيزيائية في ويندوز: A=65 C=67 V=86 X=88
        actions = {65: "select", 67: "<<Copy>>", 86: "<<Paste>>",
                   88: "<<Cut>>"}
        action = actions.get(getattr(event, "keycode", 0))
        if action is None:
            chars = {"a": "select", "c": "<<Copy>>", "v": "<<Paste>>",
                     "x": "<<Cut>>", "ش": "select", "ؤ": "<<Copy>>",
                     "ر": "<<Paste>>", "ء": "<<Cut>>"}
            action = chars.get((event.char or "").lower())
        if action is None:
            return None
        widget = event.widget
        if action == "select":
            return self._select_all(widget)
        widget.event_generate(action)
        return "break"

    def _shift(self, delta):
        year, month = self.data.year, self.data.month + delta
        if month < 1:
            year, month = year - 1, 12
        elif month > 12:
            year, month = year + 1, 1
        self.data.switch(year, month)
        self.refresh_grid()

    # أبعاد الشبكة المرسومة: الرقم والاسم يميناً ثم الأيام
    ROW_H = 46
    NUM_W = 74
    NAME_W = 300
    DAY_W = 66
    VIOL_W = 84
    DED_W = 104

    def _grid_width(self):
        return (self.NUM_W + self.NAME_W + self.VIOL_W
                + self.DED_W + 31 * self.DAY_W)

    def _visible_rows(self):
        """صفوف الكشف مجمعة بعناوين الشفتات مرتبة ببداية أول
        فترة ثم الاسم، والأرقام تصاعدياً داخل المجموعة، والخانات
        الفارغة أخيراً. العنوان tuple والخانة رقمها."""
        query = normalize(self.search_var.get())
        named = [i for i, e in enumerate(self.data.employees)
                 if e.get("name", "").strip()
                 and (not query or query in normalize(
                     e.get("name", "")))]
        rows = []
        for d, group in self.data.shift_groups(named):
            title = (self.data.shift_def_text(d["id"]) if d
                     else "لم يُحدد شفته")
            rows.append(("group", "%s (%d)" % (title, len(group))))
            rows.extend(group)
        if not query:
            empty = [i for i, e in enumerate(self.data.employees)
                     if not e.get("name", "").strip()]
            if empty:
                rows.append(("group", "خانات فارغة (%d)" % len(empty)))
                rows.extend(empty)
        return rows

    def refresh_grid(self):
        days = period_days(self.data.year, self.data.month)
        end_month = self.data.month % 12 + 1
        end_year = self.data.year + (1 if self.data.month == 12 else 0)
        self.period_label.config(
            text="كشف حضور شهر ((%d)) — من 26/%d/%d إلى 25/%d/%d"
            % (end_month, self.data.month, self.data.year,
               end_month, end_year))
        self._rows = self._visible_rows()
        height = (len(self._rows) + 1) * self.ROW_H
        self.canvas.configure(scrollregion=(0, 0, self._grid_width(), height))
        self._draw_visible()
        self._summary()

    def _yview(self, *args):
        self.canvas.yview(*args)
        self._draw_visible()

    def _wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")
        self._draw_visible()

    def _draw_visible(self):
        # يُرسم فقط ما يظهر على الشاشة، فالتكبير والتمرير خفيفان
        if not hasattr(self, "_rows"):
            return
        canvas = self.canvas
        canvas.delete("all")
        days = period_days(self.data.year, self.data.month)
        width = self._grid_width()
        top = canvas.canvasy(0)
        bottom = canvas.canvasy(canvas.winfo_height())
        first = max(0, int(top // self.ROW_H) - 1)
        last = min(len(self._rows), int(bottom // self.ROW_H) + 2)
        # العنوان
        headers = [(width - self.NUM_W, width, "الرقم"),
                   (width - self.NUM_W - self.NAME_W,
                    width - self.NUM_W, "الاسم"),
                   (width - self.NUM_W - self.NAME_W - self.VIOL_W,
                    width - self.NUM_W - self.NAME_W, "مخالفات"),
                   (width - self.NUM_W - self.NAME_W - self.VIOL_W
                    - self.DED_W,
                    width - self.NUM_W - self.NAME_W - self.VIOL_W,
                    "خصم الشهر")]
        for pos, day in enumerate(days):
            x2 = (width - self.NUM_W - self.NAME_W - self.VIOL_W
                  - self.DED_W - pos * self.DAY_W)
            headers.append((x2 - self.DAY_W, x2, str(day)))
        for x1, x2, text in headers:
            canvas.create_rectangle(x1, 0, x2, self.ROW_H,
                                    fill="black", outline="#555555")
            canvas.create_text((x1 + x2) / 2, self.ROW_H / 2, text=text,
                               fill="white",
                               font=("Segoe UI", 11, "bold"))
        for r in range(first, last):
            idx = self._rows[r]
            y1 = (r + 1) * self.ROW_H
            y2 = y1 + self.ROW_H
            if isinstance(idx, tuple):
                canvas.create_rectangle(0, y1, width, y2,
                                        fill="#DBEAFE",
                                        outline="#94A3B8")
                canvas.create_text(
                    width - 12, (y1 + y2) / 2, anchor="e",
                    text=idx[1], font=("Segoe UI", 12, "bold"),
                    fill="#1E3A8A")
                continue
            emp = self.data.employees[idx]
            name = emp.get("name", "").strip()
            band = "#DBEAFE" if (idx + 1) % 2 == 0 else "white"
            canvas.create_rectangle(width - self.NUM_W, y1, width, y2,
                                    fill=band, outline="#D1D5DB")
            canvas.create_text(width - self.NUM_W / 2, (y1 + y2) / 2,
                               text=str(emp_number(idx)),
                               font=("Segoe UI", 11, "bold"))
            nx2 = width - self.NUM_W
            nx1 = nx2 - self.NAME_W
            canvas.create_rectangle(nx1, y1, nx2, y2, fill=band,
                                    outline="#D1D5DB")
            viol_items = violations_of(emp)
            viol_note = ""
            if viol_items:
                last_v = viol_items[-1]
                viol_note = ("⚠️ %s: %s" % (
                    VIOLATION_KINDS[last_v["kind"]],
                    last_v.get("note", "")))
            name_text = name
            if name and violation_count(emp):
                name_text = "⚠️ " + name
            if name and self.data.pending_shift_note(idx):
                name_text += " ⏭ " + self.data.pending_shift_note(idx)
            canvas.create_text(
                nx2 - 8, (y1 + y2) / 2 - (8 if viol_note else 0),
                anchor="e",
                text=name_text if name
                else "— فارغ — اضغط للإضافة",
                fill="black" if name else "#9CA3AF",
                font=("Segoe UI", 11))
            if viol_note:
                canvas.create_text(
                    nx2 - 8, (y1 + y2) / 2 + 11, anchor="e",
                    text=viol_note[:52], fill="#B45309",
                    font=("Segoe UI", 8, "bold"))
            vx2 = nx1
            vx1 = vx2 - self.VIOL_W
            canvas.create_rectangle(vx1, y1, vx2, y2, fill=band,
                                    outline="#D1D5DB")
            canvas.create_text(
                (vx1 + vx2) / 2, (y1 + y2) / 2,
                text=str(violation_count(emp))
                if violation_count(emp) else "—",
                fill="#B45309" if violation_count(emp) else "#9CA3AF",
                font=("Segoe UI", 11, "bold"))
            dx2 = vx1
            dx1 = dx2 - self.DED_W
            canvas.create_rectangle(dx1, y1, dx2, y2, fill=band,
                                    outline="#D1D5DB")
            canvas.create_text(
                (dx1 + dx2) / 2, (y1 + y2) / 2,
                text=("%s ريال" % amount_text(deduction_total(emp)))
                if deduction_total(emp) else "—",
                fill="#DC2626" if deduction_total(emp) else "#9CA3AF",
                font=("Segoe UI", 11, "bold"))
            for pos, day in enumerate(days):
                x2 = dx1 - pos * self.DAY_W
                x1 = x2 - self.DAY_W
                status = emp.get("days", {}).get(str(day), "")
                punches_cell = emp.get("punches", {}).get(str(day), {})
                sup_color = supervisor_color_of(emp, day)
                off_slots = {e["slot"] for e in
                             self.data.off_shift_entries(idx, day)}
                cell_bg = ("#FECACA" if off_slots
                           else "#FED7AA" if punches_cell.get("late1")
                           or punches_cell.get("late2")
                           else LEAVE_BG if leave_of(emp, day)
                           else sup_color or STATUS_BG.get(status, band))
                night_exc = night_exception_of(emp, day)
                day_sched = day_schedule_of(emp, day)
                today_exc = today_exception_of(emp, day)
                if not self.official and status:
                    # تفاصيل التحضير: مربع اليوم مقسم على فترات
                    # دوام اليوم الفعلي
                    punches = emp.get("punches", {}).get(str(day), {})
                    two_periods = len(self.data.effective_periods(
                        emp, day)) == 2
                    squares = ([("دخول", "in1", "late1"),
                                 ("خروج", "out1", None),
                                 ("دخول", "in2", "late2"),
                                 ("خروج", "out2", None)]
                               if two_periods else
                               [("دخول", "in1", "late1"),
                                ("خروج", "out1", None)])
                    cols = 2
                    rows = (len(squares) + 1) // 2
                    sq_w = (x2 - x1) / cols
                    sq_h = (y2 - y1) / rows
                    for si, (sname, key, klate) in enumerate(squares):
                        # الدخول يميناً دائماً والخروج يساراً
                        sx1 = x2 - ((si % cols) + 1) * sq_w
                        sy1 = y1 + (si // cols) * sq_h
                        bg = ("#FECACA" if key in off_slots
                              else "#FED7AA" if klate and punches.get(klate)
                              else LEAVE_BG if leave_of(emp, day)
                              else sup_color or STATUS_BG.get(status, band)
                              if punches.get(key) else band)
                        canvas.create_rectangle(
                            sx1, sy1, sx1 + sq_w, sy1 + sq_h,
                            outline="#9CA3AF", fill=bg)
                        canvas.create_text(
                            sx1 + sq_w / 2, sy1 + sq_h / 2 - 7,
                            text=sname, font=("Segoe UI", 8, "bold"))
                        late_m = (punches.get(klate + "_min", 0)
                                  if klate else 0)
                        canvas.create_text(
                            sx1 + sq_w / 2, sy1 + sq_h / 2 + 7,
                            text=(("⚠ " if key in off_slots else "")
                                  + punches.get(key, "—")
                                  + (" تأخر %dد" % late_m if late_m else "")),
                            font=("Segoe UI", 8,
                                  "bold" if key in off_slots else "normal"),
                            fill="#DC2626" if key in off_slots
                            else "#374151")
                    if today_exc:
                        canvas.create_text(
                            x1 + 7, y1 + 7,
                            text="🌙" if night_exc else "◷",
                            font=("Segoe UI", 9, "bold"),
                            fill="#5B21B6")
                    continue
                canvas.create_rectangle(
                    x1, y1, x2, y2, outline="#D1D5DB",
                    fill=(sup_color or "#EDE9FE")
                    if today_exc and not status else cell_bg)
                if today_exc and not status and not self.official:
                    if night_exc:
                        lines = ["🌙 عمل ليلاً",
                                 "دوامه %s" % arabic_clock(
                                     night_exc["start"]),
                                 "حتى %s فجراً" % _clock12(
                                     night_exc["end"])]
                    elif day_sched["type"] == "one":
                        lines = ["دوام اليوم", "شفت واحد",
                                 "%s–%s" % (arabic_clock("12:00"),
                                            arabic_clock("24:00"))]
                    elif day_sched["type"] == "two":
                        lines = ["دوام اليوم", "شفتان",
                                 "%s–%s" % (arabic_clock("09:00"),
                                            arabic_clock("24:00"))]
                    else:
                        lines = ["دوام اليوم", "وقت يدوي",
                                 "%s–%s" % (
                                     arabic_clock(day_sched["start"]),
                                     arabic_clock(day_sched["end"]))]
                    for line_index, line in enumerate(lines):
                        canvas.create_text(
                            (x1 + x2) / 2, y1 + 14 + line_index * 17,
                            text=line,
                            font=("Segoe UI", 8, "bold"),
                            fill="#5B21B6")
                elif today_exc and not status and self.official:
                    canvas.create_text(
                        (x1 + x2) / 2, (y1 + y2) / 2,
                        text="🌙" if night_exc else "◷",
                        font=("Segoe UI", 12, "bold"), fill="#5B21B6")
                if status:
                    punches = emp.get("punches", {}).get(str(day), {})
                    clock = ""
                    if punches.get("in1"):
                        clock = punches["in1"]
                        if punches.get("out1"):
                            clock += "←" + punches["out1"]
                        if punches.get("in2"):
                            clock += " " + punches["in2"]
                            if punches.get("out2"):
                                clock += "←" + punches["out2"]
                    elif leave_of(emp, day):
                        clock = leave_of(emp, day)["type"]
                    else:
                        clock = emp.get("times", {}).get(str(day), "")
                    late_min = (punches.get("late1_min", 0)
                                + punches.get("late2_min", 0))
                    label = SYMBOL.get(status, "")
                    absence_note = shift_absence_text(emp, day)
                    if absence_note and not self.official:
                        label += " — " + absence_note.replace(
                            "غياب الشفت ", "غائب ")
                    if today_exc and not self.official:
                        label = ("🌙 " if night_exc else "◷ ") + label
                    if self.official:
                        label = label.split(" ")[0]
                        absences = shift_absences_of(emp, day)
                        if len(absences) == 1:
                            label += (" ص" if "morning" in absences
                                      else " م")
                        if today_exc:
                            label += "🌙" if night_exc else "◷"
                    canvas.create_text(
                        (x1 + x2) / 2,
                        y1 + (14 if self.official else 11),
                        text=label,
                        font=("Segoe UI", 12 if self.official else 10,
                              "bold"))
                    if clock and not self.official:
                        canvas.create_text(
                            (x1 + x2) / 2, y1 + 26,
                            text=("⚠ في غير دوامه " + clock
                                  if off_slots else clock),
                            font=("Segoe UI", 8,
                                  "bold" if off_slots else "normal"),
                            fill="#DC2626" if off_slots else "#374151")
                    if late_min and not self.official:
                        canvas.create_text(
                            (x1 + x2) / 2, y1 + 39,
                            text="تأخر %d دقيقة" % late_min,
                            font=("Segoe UI", 8, "bold"), fill="#B45309")

    def _canvas_click(self, event):
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        r = int(y // self.ROW_H) - 1
        if r < 0 or r >= len(getattr(self, "_rows", [])):
            return
        idx = self._rows[r]
        if isinstance(idx, tuple):
            return
        width = self._grid_width()
        name_x2 = width - self.NUM_W
        name_x1 = name_x2 - self.NAME_W
        if name_x1 <= x < name_x2:
            if self.data.employees[idx].get("name", "").strip():
                self._edit_dialog(idx)
            else:
                self._assign_dialog(idx)
            return
        days_x1 = name_x1 - self.VIOL_W - self.DED_W
        if x >= days_x1:
            # عمودا المخالفات والخصم: الضغط يفتح حوار المخالفات
            if self.data.employees[idx].get("name", "").strip():
                today = datetime.date.today()
                days_now = period_days(self.data.year, self.data.month)
                self._violation_dialog(
                    idx, today.day if today.day in days_now
                    else days_now[-1])
            return
        pos = int((days_x1 - x) // self.DAY_W)
        days = period_days(self.data.year, self.data.month)
        if pos < 0 or pos >= len(days):
            return
        emp = self.data.employees[idx]
        if not emp.get("name", "").strip():
            return
        day = days[pos]
        current = emp.get("days", {}).get(str(day), "") or "غير محضّر"
        clock = emp.get("times", {}).get(str(day), "")
        menu = tk.Menu(self, tearoff=0)
        menu.add_command(
            label="%d — %s — يوم %d: %s%s"
            % (emp_number(idx), emp["name"], day, current,
               " الساعة " + arabic_clock(clock) if clock else ""),
            state="disabled")
        menu.add_separator()
        for status in STATUSES:
            menu.add_command(
                label=("✓ " if status == current else "") + status,
                command=(lambda: self._leave_dialog(idx, day))
                if status == "إجازة" else
                (lambda s=status: self._set_cell(idx, day, s)))
        menu.add_separator()
        today_text = today_exception_text(emp, day)
        if today_text:
            menu.add_command(label=today_text, state="disabled")
        menu.add_command(label="🕐 نسيت تحضيره",
                         command=lambda: self._forgot_dialog(idx, day))
        menu.add_command(label="دوام اليوم",
                         command=lambda: self._today_dialog(idx, day))
        menu.add_separator()
        for label in ("⚠️ مخالفة", "📄 إنذار", "💸 خصم بمبلغ"):
            menu.add_command(
                label=label,
                command=lambda lb=label: self._violation_dialog(
                    idx, day, VIOLATION_BUTTONS[lb]))
        if violations_of(emp):
            menu.add_command(
                label="إلغاء مخالفة/خصم مسجل",
                command=lambda: self._violation_dialog(idx, day))
        menu.add_separator()
        menu.add_command(label="🗑 إلغاء التحضير",
                         command=lambda: self._cancel_dialog(idx, day))
        menu.tk_popup(event.x_root, event.y_root)

    def _refresh_after_night(self, day):
        self._draw_visible()
        self._summary()
        today = datetime.date.today()
        if day == today.day:
            try:
                for key in list(self.bot._absent_local()):
                    if key.startswith(today.isoformat() + "|"):
                        self.bot.refresh_absent_alert(key, today)
                self.bot.check_absent_alerts()
            except Exception:
                pass

    _refresh_after_today = _refresh_after_night

    def _cancel_night(self, idx, day):
        if self._period_locked() and not self._unlock_period():
            return
        if self.data.cancel_night_exception(idx, day):
            self._refresh_after_night(day)
        else:
            messagebox.showwarning(
                "استثناء العمل الليلي",
                "لا يوجد استثناء عمل ليلي لهذا العامل.")

    def _schedule_result_dialog(self, idx, day, headline):
        """نتيجة ضبط الدوام في اللوحة: توضح أن الدخول لم يُسجل
        بعد وتتيح تحضيره فوراً إن كان حاضراً اليوم."""
        emp = self.data.employees[idx]
        text = self.bot._today_result_text(idx, day, headline)
        win = tk.Toplevel(self)
        win.title("دوام اليوم")
        win.geometry("470x300")
        win.transient(self)
        tk.Label(win, text=text, font=("Segoe UI", 12),
                 wraplength=430, justify="right").pack(pady=(16, 10))
        entered = self.bot._entered(idx, day)
        is_today = (period_date(self.data.year, self.data.month, day)
                    == datetime.date.today())
        if not entered and is_today:
            def enter_now():
                now = datetime.datetime.now().strftime("%H:%M")
                info = self.data.off_shift_info(idx, day, now)
                if info and not messagebox.askyesno(
                        "تحضير في غير دوامه",
                        "⚠️ انتبه، هذا تحضير في غير دوامه\n"
                        "%d — %s\nدوامه %s، والآن %s\n"
                        "هل أنت متأكد أنك تقصده هو؟"
                        % (emp_number(idx), emp["name"],
                           info["shift_label"], arabic_clock(now)),
                        parent=win):
                    return
                try:
                    result = self.data.punch_verified(
                        idx, "in", day, now, source="البرنامج",
                        date=datetime.date.today())
                except SaveError:
                    messagebox.showwarning(
                        "دوام اليوم",
                        "⚠️ لم يُحفظ دخوله، أعد المحاولة. "
                        "لم يُسجل شيء.", parent=win)
                    return
                win.destroy()
                self._refresh_after_today(day)
                if result["ok"]:
                    self.bot.notify_off_shift(
                        idx, result["day"], now, "البرنامج")
                    messagebox.showinfo(
                        "دوام اليوم",
                        "✓ %d — %s %s يوم %d الساعة %s"
                        % (emp_number(idx), emp["name"],
                           result["label"], day,
                           arabic_clock(now)))
                else:
                    messagebox.showwarning(
                        "دوام اليوم",
                        "⚠️ لم يُسجل دخوله: %s." % result["reason"])
            tk.Button(win, text="🟢 حضّر دخوله الآن",
                      font=("Segoe UI", 13, "bold"),
                      command=enter_now).pack(pady=6)
        tk.Button(win, text="إغلاق", font=("Segoe UI", 12),
                  command=win.destroy).pack(pady=6)

    def _today_dialog(self, idx, day):
        """حوار «دوام اليوم» من خلية العامل: شفت واحد/شفتان اليوم،
        عمل ليلاً، وقت يدوي بداية ونهاية، أو إلغاء والرجوع
        للأصلي. الشفت الأصلي لا يتغير لباقي الأيام، وإن كان
        دخل أُعيد حسابه فوراً وبقي دخوله."""
        if self._period_locked() and not self._unlock_period():
            return
        emp = self.data.employees[idx]
        win = tk.Toplevel(self)
        win.title("دوام اليوم")
        win.geometry("470x620")
        win.transient(self)
        tk.Label(win, text="دوام اليوم %d — %s — يوم %d"
                 % (emp_number(idx), emp["name"], day),
                 font=("Segoe UI", 13, "bold")).pack(pady=(12, 2))
        current = today_exception_text(emp, day)
        tk.Label(win, text="شفته الأصلي: %s%s"
                 % (self.data.shift_label(idx),
                    "\nالحالي: " + current if current else ""),
                 font=("Segoe UI", 11), wraplength=430).pack(pady=4)

        def done(headline):
            win.destroy()
            self._refresh_after_today(day)
            self._schedule_result_dialog(idx, day, headline)

        def apply_type(sched_type):
            record = self.data.set_day_schedule(
                idx, day, sched_type, by="البرنامج",
                source="البرنامج")
            done("ضُبط دوامه: %s" % day_schedule_text(record))

        row = tk.Frame(win)
        row.pack(pady=8)
        tk.Button(row, text="شفت واحد اليوم\n%s–%s"
                  % (arabic_clock("12:00"), arabic_clock("24:00")),
                  font=("Segoe UI", 12, "bold"), width=18,
                  command=lambda: apply_type("one")).pack(
                      side="right", padx=4)
        tk.Button(row, text="شفتان اليوم\n%s–%s و%s–%s"
                  % (arabic_clock("09:00"), arabic_clock("12:00"),
                     arabic_clock("16:00"), arabic_clock("24:00")),
                  font=("Segoe UI", 12, "bold"), width=22,
                  command=lambda: apply_type("two")).pack(
                      side="right", padx=4)
        tk.Label(win, text="🌙 عمل ليلاً: متى انتهى فجراً؟ سيرتاح "
                           "12 ساعة ويداوم عصراً بنفس الرقم.",
                 font=("Segoe UI", 11, "bold")).pack(pady=(12, 4))

        def apply_night(end_text):
            end = parse_night_end(end_text)
            if not end:
                messagebox.showwarning(
                    "وقت غير صحيح",
                    "اكتب وقت انتهاء العمل الليلي فجراً بالساعة "
                    "والدقائق، مثل 6:30 أو ٦:٣٠ أو 6:30 صباحاً. "
                    "لم يُسجل شيء.", parent=win)
                return
            exc = self.data.set_night_exception(
                idx, day, end, by="البرنامج", source="البرنامج")
            done("🌙 ضُبط دوامه: %s" % night_exception_text(exc))

        quick = tk.Frame(win)
        quick.pack(pady=4)
        for label, end in (("4 فجراً", "04:00"), ("5 فجراً", "05:00"),
                           ("6 فجراً", "06:00")):
            tk.Button(quick, text=label,
                      font=("Segoe UI", 12, "bold"), width=10,
                      command=lambda e=end: apply_night(e)).pack(
                          side="right", padx=4)
        night_entry = tk.Entry(win, font=("Segoe UI", 14), width=14,
                               justify="center")
        night_entry.pack(pady=4)
        tk.Button(win, text="حفظ عمل ليلاً بوقت آخر",
                  font=("Segoe UI", 11, "bold"),
                  command=lambda: apply_night(
                      night_entry.get())).pack(pady=2)
        tk.Label(win, text="وقت يدوي لدوام اليوم: البداية والنهاية "
                           "بالساعة والدقائق، 24 ساعة مثل 14:00 "
                           "و22:00 أو 12 ساعة مع الكلمة مثل 2 ظهراً "
                           "و10 ليلاً. 12 صباحاً تعني 12:00 بعد "
                           "منتصف الليل بداية اليوم، و12 ليلاً "
                           "نهاية اليوم 24:00.",
                 font=("Segoe UI", 11), wraplength=430).pack(
                     pady=(14, 4))
        manual_row = tk.Frame(win)
        manual_row.pack(pady=4)
        tk.Label(manual_row, text="البداية:",
                 font=("Segoe UI", 11, "bold")).pack(side="right")
        start_entry = tk.Entry(manual_row, font=("Segoe UI", 14),
                               width=12, justify="center")
        start_entry.pack(side="right", padx=4)
        tk.Label(manual_row, text="النهاية:",
                 font=("Segoe UI", 11, "bold")).pack(side="right")
        end_entry = tk.Entry(manual_row, font=("Segoe UI", 14),
                             width=12, justify="center")
        end_entry.pack(side="right", padx=4)

        def apply_manual():
            record = self.data.set_day_schedule(
                idx, day, "manual", by="البرنامج",
                source="البرنامج", start_text=start_entry.get(),
                end_text=end_entry.get())
            if record is None:
                messagebox.showwarning(
                    "وقت غير صحيح",
                    "اكتب بداية ونهاية صحيحتين والنهاية بعد "
                    "البداية، مثل 14:00 إلى 22:00 أو 2 ظهراً "
                    "إلى 10 ليلاً. لم يُسجل شيء.", parent=win)
                return
            done("ضُبط دوامه: %s" % day_schedule_text(record))

        tk.Button(win, text="حفظ الوقت اليدوي",
                  font=("Segoe UI", 12, "bold"),
                  command=apply_manual).pack(pady=6)
        if current:
            def apply_cancel():
                self.data.cancel_today_schedule(
                    idx, day, source="البرنامج")
                done("أُلغي دوام اليوم ورجع لشفته الأصلي")
            tk.Button(win, text="إلغاء دوام اليوم والرجوع "
                                "للشفت الأصلي",
                      font=("Segoe UI", 11, "bold"),
                      command=apply_cancel).pack(pady=4)
        tk.Button(win, text="إغلاق", font=("Segoe UI", 11),
                  command=win.destroy).pack(pady=4)

    def _leave_dialog(self, idx, day):
        """حوار «إجازة» من خلية العامل/اسمه في لوحة التحكم:
        من تاريخ إلى تاريخ ونوع الإجازة، وإنهاؤها إن عاد قبل
        موعده. أيامها «إجازة» في الكشفين إن امتدت عبر شهرين،
        ولا إشعارات فيها، ويعود لشفته بعد تاريخها وحده."""
        if self._period_locked() and not self._unlock_period():
            return
        emp = self.data.employees[idx]
        records = leave_records(emp)
        clicked = period_date(self.data.year, self.data.month, day)
        current = next(
            (r for r in records
             if r["from"] <= clicked.isoformat() <= r["to"]), None)
        # إجازة انتهت أمس تظهر أيضاً: عودته اليوم هي اليوم
        # التالي لنهايتها، فيُنهيها بتاريخ اليوم دون تحذير
        upcoming = current or next(
            (r for r in sorted(records, key=lambda r: r["from"])
             if r["to"] >= (datetime.date.today()
                            - datetime.timedelta(days=1)).isoformat()
             and not (r.get("ended_early")
                      and r["ended_early"]
                      <= datetime.date.today().isoformat())), None)
        win = tk.Toplevel(self)
        win.title("إجازة")
        win.geometry("470x520")
        win.transient(self)
        tk.Label(win, text="إجازة %d — %s"
                 % (emp_number(idx), emp["name"]),
                 font=("Segoe UI", 13, "bold")).pack(pady=(12, 2))
        if upcoming:
            tk.Label(win, text="الحالية: " + leave_text(
                upcoming, with_by=True),
                font=("Segoe UI", 11, "bold"), fg="#1D4ED8",
                wraplength=430).pack(pady=4)
        tk.Label(win, text="من تاريخ إلى تاريخ (مثل 28/12/2026 "
                           "إلى 5/1/2027):",
                 font=("Segoe UI", 11)).pack(pady=(10, 2))
        row = tk.Frame(win)
        row.pack(pady=4)
        tk.Label(row, text="من:", font=("Segoe UI", 11, "bold")
                 ).pack(side="right")
        from_entry = tk.Entry(row, font=("Segoe UI", 13), width=13,
                              justify="center")
        from_entry.pack(side="right", padx=4)
        tk.Label(row, text="إلى:", font=("Segoe UI", 11, "bold")
                 ).pack(side="right")
        to_entry = tk.Entry(row, font=("Segoe UI", 13), width=13,
                            justify="center")
        to_entry.pack(side="right", padx=4)
        start_default = (parse_leave_date(upcoming["from"])
                         if upcoming else clicked)
        end_default = (parse_leave_date(upcoming["to"])
                       if upcoming else clicked
                       + datetime.timedelta(days=6))
        from_entry.insert(0, "%d/%d/%d" % (
            start_default.day, start_default.month, start_default.year))
        to_entry.insert(0, "%d/%d/%d" % (
            end_default.day, end_default.month, end_default.year))
        tk.Label(win, text="نوع الإجازة:",
                 font=("Segoe UI", 11, "bold")).pack(pady=(12, 2))
        type_var = tk.StringVar(
            value=upcoming["type"] if upcoming else "سنوية")
        type_row = tk.Frame(win)
        type_row.pack()
        for leave_type in LEAVE_TYPES:
            tk.Radiobutton(type_row, text=leave_type, value=leave_type,
                           variable=type_var,
                           font=("Segoe UI", 12)).pack(
                               side="right", padx=8)

        def refresh():
            self.refresh_grid()
            today = datetime.date.today()
            try:
                for key in list(self.bot._absent_local()):
                    if key.startswith(today.isoformat() + "|"):
                        self.bot.refresh_absent_alert(key, today)
            except Exception:
                pass

        def apply():
            record = self.data.set_leave(
                idx, from_entry.get(), to_entry.get(), type_var.get(),
                by="البرنامج", source="البرنامج")
            if record is None:
                messagebox.showwarning(
                    "إجازة",
                    "اكتب تاريخين صحيحين ونهاية الإجازة بعد "
                    "بدايتها أو في يومها، مثل 28/12/2026 إلى "
                    "5/1/2027. لم يُسجل شيء.", parent=win)
                return
            win.destroy()
            refresh()
            messagebox.showinfo(
                "إجازة", "سُجّلت %s ✓\nأيامها «إجازة» في الكشف، "
                "ولا إشعارات لم يحضر فيها، ويعود لشفته بعد "
                "تاريخها." % leave_text(record))

        tk.Button(win, text="حفظ الإجازة",
                  font=("Segoe UI", 12, "bold"),
                  command=apply).pack(pady=12)
        if upcoming:
            tk.Label(win, text="عاد قبل موعده؟ تاريخ عودته:",
                     font=("Segoe UI", 11, "bold")).pack(pady=(8, 2))
            return_entry = tk.Entry(win, font=("Segoe UI", 13),
                                    width=13, justify="center")
            today = datetime.date.today()
            return_entry.insert(0, "%d/%d/%d" % (
                today.day, today.month, today.year))
            return_entry.pack(pady=4)

            def apply_end():
                ended = self.data.end_leave(
                    idx, return_entry.get(), source="البرنامج")
                if ended is None:
                    messagebox.showwarning(
                        "إنهاء الإجازة",
                        "اكتب تاريخ عودة صحيحاً أثناء الإجازة أو "
                        "في اليوم التالي لنهايتها، مثل 2/1/2027. "
                        "تاريخ قبل بدايتها أو بعد نهايتها بأكثر "
                        "من يوم لا يُقبل. لم يتغير شيء.", parent=win)
                    return
                win.destroy()
                refresh()
                messagebox.showinfo(
                    "إنهاء الإجازة",
                    "أُنهيت إجازة %s، ويرجع لشفته من تاريخ "
                    "عودته ✓" % emp["name"])

            tk.Button(win, text="إنهاء الإجازة",
                      font=("Segoe UI", 12, "bold"),
                      fg="#B45309", command=apply_end).pack(pady=6)
        tk.Button(win, text="إغلاق", font=("Segoe UI", 11),
                  command=win.destroy).pack(pady=4)

    def _night_dialog(self, idx, day):
        """حوار استثناء العمل الليلي من قائمة خلية العامل:
        أزرار سريعة 4/5/6 فجراً أو وقت آخر يدوي بالساعة والدقائق."""
        if self._period_locked() and not self._unlock_period():
            return
        emp = self.data.employees[idx]
        win = tk.Toplevel(self)
        win.title("🌙 عمل ليلاً")
        win.geometry("430x330")
        win.transient(self)
        tk.Label(win, text="🌙 %d — %s — يوم %d"
                 % (emp_number(idx), emp["name"], day),
                 font=("Segoe UI", 13, "bold")).pack(pady=(12, 2))
        tk.Label(win, text="متى انتهى عمله الليلي فجراً؟ سيرتاح "
                           "12 ساعة ويداوم عصراً بنفس الرقم، وشفته "
                           "الأصلي لا يتغير لباقي الأيام.",
                 font=("Segoe UI", 11), wraplength=400).pack(pady=4)
        exc = night_exception_of(emp, day)
        if exc:
            tk.Label(win, text="الحالي: " + night_exception_text(exc),
                     font=("Segoe UI", 11, "bold"),
                     fg="#5B21B6").pack(pady=2)

        def apply(end_text):
            end = parse_night_end(end_text)
            if not end:
                messagebox.showwarning(
                    "وقت غير صحيح",
                    "اكتب وقت انتهاء العمل الليلي فجراً بالساعة "
                    "والدقائق، مثل 6:30 أو ٦:٣٠ أو 6:30 صباحاً. "
                    "لم يُسجل شيء.",
                    parent=win)
                return
            try:
                exc = self.data.set_night_exception(
                    idx, day, end, by="البرنامج", source="البرنامج")
            except SaveError:
                messagebox.showwarning(
                    "🌙 عمل ليلاً",
                    "⚠️ لم يُحفظ العمل الليلي، أعد المحاولة. "
                    "لم يُسجل شيء.", parent=win)
                return
            win.destroy()
            self._refresh_after_night(day)
            self._schedule_result_dialog(
                idx, day, "🌙 ضُبط دوامه: %s"
                % night_exception_text(exc))

        quick = tk.Frame(win)
        quick.pack(pady=8)
        for label, end in (("4 فجراً", "04:00"), ("5 فجراً", "05:00"),
                           ("6 فجراً", "06:00")):
            tk.Button(quick, text=label, font=("Segoe UI", 12, "bold"),
                      width=10,
                      command=lambda e=end: apply(e)).pack(
                          side="right", padx=4)
        tk.Label(win, text="وقت آخر (ساعة:دقائق):",
                 font=("Segoe UI", 11)).pack(pady=(8, 2))
        entry = tk.Entry(win, font=("Segoe UI", 14), width=12,
                         justify="center")
        entry.pack()
        entry.focus_set()
        tk.Button(win, text="حفظ الوقت الآخر",
                  font=("Segoe UI", 12, "bold"),
                  command=lambda: apply(entry.get())).pack(pady=8)
        entry.bind("<Return>", lambda _e: apply(entry.get()))
        if exc:
            tk.Button(win, text="🌙 إلغاء استثناء العمل الليلي",
                      font=("Segoe UI", 11),
                      command=lambda: (win.destroy(),
                                       self._cancel_night(idx, day))
                      ).pack(pady=2)
        tk.Button(win, text="إغلاق", font=("Segoe UI", 11),
                  command=win.destroy).pack(pady=4)

    def _forgot_dialog(self, idx, day):
        """حوار «نسيت تحضيره» من خلية العامل: دخول أم خروج، وقت
        فعلي يدوي، وسبب؛ يُسجل بوقته الحقيقي لا وقت التصحيح."""
        if self._period_locked() and not self._unlock_period():
            return
        emp = self.data.employees[idx]
        win = tk.Toplevel(self)
        win.title("🕐 نسيت تحضيره")
        win.geometry("460x480")
        win.transient(self)
        tk.Label(win, text="🕐 %d — %s — يوم %d"
                 % (emp_number(idx), emp["name"], day),
                 font=("Segoe UI", 13, "bold")).pack(pady=(12, 2))
        tk.Label(win, text="المنسي دخول أم خروج؟",
                 font=("Segoe UI", 11, "bold")).pack(pady=(8, 2))
        kind_var = tk.StringVar(value="in")
        kinds = tk.Frame(win)
        kinds.pack()
        tk.Radiobutton(kinds, text="🟢 دخول", value="in",
                       variable=kind_var,
                       font=("Segoe UI", 12, "bold")).pack(
                           side="right", padx=10)
        tk.Radiobutton(kinds, text="🔴 خروج", value="out",
                       variable=kind_var,
                       font=("Segoe UI", 12, "bold")).pack(
                           side="right", padx=10)
        tk.Label(win, text="الوقت الفعلي (ساعة:دقائق، مثل 9:05 "
                           "أو ٩:٠٥ أو 18:10 أو 6:10 مغرباً):",
                 font=("Segoe UI", 11)).pack(pady=(12, 2))
        entry = tk.Entry(win, font=("Segoe UI", 14), width=12,
                         justify="center")
        entry.pack()
        entry.focus_set()
        tk.Label(win, text="السبب:", font=("Segoe UI", 11, "bold")
                 ).pack(pady=(12, 2))
        reason_var = tk.StringVar(value="نسيان المشرف")
        for reason in ("نسيان المشرف", "انشغال", "سبب آخر"):
            tk.Radiobutton(win, text=reason, value=reason,
                           variable=reason_var,
                           font=("Segoe UI", 11)).pack(anchor="e",
                                                        padx=70)
        other = tk.Entry(win, font=("Segoe UI", 12), width=34,
                         justify="right")
        other.pack(pady=4)

        def apply():
            actual = parse_clock_time(entry.get())
            if not actual:
                messagebox.showwarning(
                    "وقت غير صحيح",
                    "اكتب الوقت الفعلي بالساعة والدقائق، مثل "
                    "9:05 أو ٩:٠٥ أو 18:10 أو 6:10 مغرباً. لم يُسجل شيء.",
                    parent=win)
                entry.focus_set()
                return
            reason = reason_var.get()
            if reason == "سبب آخر":
                reason = other.get().strip()
                if not reason:
                    messagebox.showwarning(
                        "السبب", "اكتب سبب نسيان التحضير.",
                        parent=win)
                    other.focus_set()
                    return
            result = self.data.correct_punch(
                idx, kind_var.get(), day, actual, by="البرنامج",
                reason=reason, source="البرنامج")
            if not result.get("ok"):
                messagebox.showwarning(
                    "نسيت تحضيره",
                    result.get("error", "لم يُسجل شيء."),
                    parent=win)
                entry.focus_set()
                return
            win.destroy()
            self._draw_visible()
            self._summary()
            today = datetime.date.today()
            if result["day"] == today.day or day == today.day:
                try:
                    for key in list(self.bot._absent_local()):
                        if key.startswith(today.isoformat() + "|"):
                            self.bot.refresh_absent_alert(key, today)
                except Exception:
                    pass
            messagebox.showinfo(
                "نسيت تحضيره",
                "✓ %s\nيوم %d: %s — %s"
                % (result["text"], result["day"], result["label"],
                   result["status"] or "—"))

        tk.Button(win, text="حفظ التصحيح",
                  font=("Segoe UI", 12, "bold"),
                  command=apply).pack(pady=10)
        entry.bind("<Return>", lambda _e: apply())
        tk.Button(win, text="إغلاق", font=("Segoe UI", 11),
                  command=win.destroy).pack(pady=2)

    def _period_locked(self):
        """شهر انتهى مقفل: لا تعديل إلا بكود المدير."""
        cur_year, cur_month = today_period()
        if (self.data.year, self.data.month) >= (cur_year, cur_month):
            return False
        return (self.data.year, self.data.month) not in getattr(
            self, "_unlocked_periods", set())

    def _unlock_period(self):
        code = simpledialog.askstring(
            "شهر مقفل",
            "هذا الشهر انتهى ومقفل. أدخل كود المدير لفتح التعديل:",
            parent=self, show="*")
        if code is None:
            return False
        saved = ""
        try:
            saved = json.loads(open(BOT_FILE, encoding="utf-8").read()
                               ).get("code", "")
        except Exception:
            pass
        if saved and code.strip() == saved.strip():
            if not hasattr(self, "_unlocked_periods"):
                self._unlocked_periods = set()
            self._unlocked_periods.add((self.data.year, self.data.month))
            self.data.log("فتح قفل شهر %d/%d بكود المدير"
                          % (self.data.month, self.data.year))
            return True
        messagebox.showwarning("شهر مقفل", "الكود غير صحيح.")
        return False

    def _cancel_dialog(self, idx, day):
        """إلغاء التحضير بالشفت مع الوقت لا اليوم كاملاً فوراً:
        الصباحي/الظهر/العصرية الموجود فقط، واليوم كاملاً خيار
        صريح أخير بتأكيد ثانٍ يسمي العامل واليوم."""
        if self._period_locked() and not self._unlock_period():
            return
        emp = self.data.employees[idx]
        options = self.data.cancel_options(idx, day)
        if not options and not emp.get("days", {}).get(str(day)):
            messagebox.showinfo(
                "إلغاء التحضير",
                "لا تحضير مسجل برقم %d — %s — يوم %d، فلا شيء يُلغى."
                % (emp_number(idx), emp["name"], day))
            return
        win = tk.Toplevel(self)
        win.title("إلغاء التحضير")
        win.geometry("470x340")
        win.transient(self)
        tk.Label(win, text="إلغاء تحضير رقم %d — %s — يوم %d\n"
                 "إلغاء تحضير الصباح أم الظهر أم العصرية؟ اختر الشفت بوقته:"
                 % (emp_number(idx), emp["name"], day),
                 font=("Segoe UI", 12, "bold"), wraplength=430,
                 justify="right").pack(pady=(16, 10))
        def apply(which):
            if which == "all":
                detail = "، ".join(o["text"] for o in options)
                if not messagebox.askyesno(
                        "تأكيد أخير",
                        "إلغاء تحضير اليوم كاملاً لرقم %d — %s — "
                        "يوم %d؟\n%s\nسيصير اليوم فارغاً كله."
                        % (emp_number(idx), emp["name"], day, detail),
                        parent=win):
                    return
            try:
                result = self.data.cancel_attendance_verified(
                    idx, day, which, source="البرنامج",
                    date=datetime.date.today())
            except SaveError:
                messagebox.showwarning(
                    "إلغاء التحضير",
                    "⚠️ لم يُحفظ الإلغاء، أعد المحاولة. لم يُلغَ شيء.",
                    parent=win)
                self.data.refresh_if_changed()
                return
            win.destroy()
            self._draw_visible()
            self._summary()
            if result["ok"]:
                messagebox.showinfo("إلغاء التحضير",
                                    result["text"] + " ✓")
            else:
                messagebox.showwarning("إلغاء التحضير",
                                       result["reason"])
        for option in options:
            tk.Button(win, text="إلغاء " + option["text"],
                      font=("Segoe UI", 12, "bold"),
                      command=lambda w=option["which"]: apply(w)
                      ).pack(fill="x", padx=24, pady=4)
        tk.Button(win, text="إلغاء اليوم كاملاً",
                  font=("Segoe UI", 12, "bold"),
                  command=lambda: apply("all")).pack(
                      fill="x", padx=24, pady=4)
        tk.Button(win, text="تراجع", font=("Segoe UI", 12),
                  command=win.destroy).pack(fill="x", padx=24, pady=4)

    def _absent_dialog(self, idx, day):
        """غياب عامل الشفتين من اللوحة: الصباحي أم المسائي
        مع الوقت، فيُسجل غياب ذلك الشفت وحده لا اليوم كاملاً."""
        emp = self.data.employees[idx]
        options = self.data.absent_options(idx, day)
        win = tk.Toplevel(self)
        win.title("غياب الشفت")
        win.geometry("470x300")
        win.transient(self)
        tk.Label(win, text="غياب رقم %d — %s — يوم %d\n"
                 "غياب الشفت الصباحي أم المسائي؟ اختر الشفت بوقته:"
                 % (emp_number(idx), emp["name"], day),
                 font=("Segoe UI", 12, "bold"), wraplength=430,
                 justify="right").pack(pady=(16, 10))
        def apply(which):
            try:
                result = self.data.edit_shift_absence(
                    idx, day, which, source="البرنامج",
                    time_text=datetime.datetime.now().strftime(
                        "%H:%M"),
                    date=datetime.date.today())
            except SaveError:
                messagebox.showwarning(
                    "غياب الشفت",
                    "⚠️ لم يُحفظ الغياب، أعد المحاولة. لم يُسجل شيء.",
                    parent=win)
                self.data.refresh_if_changed()
                return
            win.destroy()
            self._draw_visible()
            self._summary()
            messagebox.showinfo("غياب الشفت", result["text"] + " ✓")
        for option in options:
            tk.Button(win, text="غياب " + option["text"],
                      font=("Segoe UI", 12, "bold"),
                      command=lambda w=option["which"]: apply(w)
                      ).pack(fill="x", padx=24, pady=4)
        tk.Button(win, text="تراجع", font=("Segoe UI", 12),
                  command=win.destroy).pack(fill="x", padx=24, pady=4)

    def _set_cell(self, idx, day, status):
        if self._period_locked() and not self._unlock_period():
            return
        if status == "غائب" and len(self.data.effective_periods(
                self.data.employees[idx], day)) == 2:
            self._absent_dialog(idx, day)
            return
        try:
            self.data.set_status(
                self.data.employees[idx], day, status,
                number=emp_number(idx),
                time_text=datetime.datetime.now().strftime("%H:%M"))
        except SaveError:
            messagebox.showwarning(
                "كشف التحضير",
                "⚠️ لم يُحفظ التحضير، أعد المحاولة. لم يُسجل شيء.")
            self.data.refresh_if_changed()
        self._draw_visible()
        self._summary()

    def _summary(self):
        day = datetime.date.today().day
        days = period_days(self.data.year, self.data.month)
        if day not in days:
            self.summary_label.config(
                text="الفترة المعروضة ليست فترة اليوم — التحضير فيها متاح بالضغط على الخلايا")
            return
        counts, missing = {}, 0
        total = 0
        for emp in self.data.employees:
            if not emp.get("name", "").strip():
                continue
            total += 1
            status = emp.get("days", {}).get(str(day), "")
            if status:
                counts[status] = counts.get(status, 0) + 1
            else:
                now = datetime.datetime.now()
                if today_exception_of(emp, day) and (
                        now.hour * 60 + now.minute
                        < self.data.effective_periods(emp, day)[0][0]):
                    continue  # قبل بداية دوامه: لا يظهر لم يُحضّر
                missing += 1
        parts = ["اليوم %d:" % day]
        parts += ["%s %d" % (s, counts[s]) for s in STATUSES if s in counts]
        parts.append("لم يُحضَّروا %d من %d" % (missing, total))
        self.summary_label.config(text="  •  ".join(parts))

    def _single_window(self, key):
        windows = getattr(self, "_open_windows", None)
        if windows is None:
            windows = self._open_windows = {}
        win = windows.get(key)
        if win is not None:
            try:
                if win.winfo_exists():
                    win.lift()
                    win.focus_set()
                    return None
            except Exception:
                pass
        win = tk.Toplevel(self)
        windows[key] = win
        win.bind("<Destroy>",
                 lambda e, k=key: self._open_windows.pop(k, None)
                 if e.widget is win else None)
        return win

    def _settle_dialog(self):
        win = self._single_window("settle")
        if win is None:
            return
        win.title("تصفية عامل")
        win.geometry("420x220")
        tk.Label(win, text="رقم العامل المراد تصفيته (1001 إلى 1100):",
                 font=("Segoe UI", 12)).pack(pady=(16, 4))
        var = tk.StringVar()
        tk.Entry(win, textvariable=var, width=16,
                 font=("Segoe UI", 14), justify="center").pack()

        def do_settle():
            text = var.get().strip()
            if not text.isdigit():
                messagebox.showwarning("تصفية", "أدخل رقم العامل.")
                return
            idx = int(text) - NUMBER_BASE
            if not (0 <= idx < len(self.data.employees)):
                messagebox.showwarning("تصفية", "لا يوجد رقم بهذا الرقم.")
                return
            name = self.data.employees[idx].get("name", "").strip()
            if not name:
                messagebox.showwarning(
                    "تصفية", "الرقم %s فارغ أصلاً." % text)
                return
            if not messagebox.askyesno(
                    "تصفية",
                    "تصفية رقم %s — %s؟\nسينتقل اسمه إلى خانة التصفية، "
                    "ويبقى رقمه فارغاً لعامل آخر." % (text, name)):
                return
            self.data.settle(idx)
            win.destroy()
            self.refresh_grid()
            messagebox.showinfo(
                "تصفية", "تمت تصفية %s، ورقمه %s صار فارغاً متاحاً."
                % (name, text))

        tk.Button(win, text="تصفية", font=("Segoe UI", 12, "bold"),
                  command=do_settle).pack(pady=14)

    def _remove_dialog(self):
        win = self._single_window("remove")
        if win is None:
            return
        win.title("إزالة من الكشف")
        win.geometry("420x220")
        tk.Label(win, text="رقم العامل المراد إزالته (1001 إلى 1100):",
                 font=("Segoe UI", 12)).pack(pady=(16, 4))
        var = tk.StringVar()
        tk.Entry(win, textvariable=var, width=16,
                 font=("Segoe UI", 14), justify="center").pack()

        def do_remove():
            text = var.get().strip()
            if not text.isdigit():
                messagebox.showwarning("إزالة", "أدخل رقم العامل.")
                return
            idx = int(text) - NUMBER_BASE
            if not (0 <= idx < len(self.data.employees)):
                messagebox.showwarning("إزالة", "لا يوجد رقم بهذا الرقم.")
                return
            name = self.data.employees[idx].get("name", "").strip()
            if not name:
                messagebox.showwarning("إزالة", "الرقم %s فارغ أصلاً."
                                       % text)
                return
            if not messagebox.askyesno(
                    "إزالة من الكشف",
                    "إزالة رقم %s — %s من الكشف؟\nسينتقل إلى قائمة "
                    "المزالين حتى ترجعه، ويبقى رقمه فارغاً."
                    % (text, name)):
                return
            self.data.remove_worker(idx)
            win.destroy()
            self.refresh_grid()
            messagebox.showinfo(
                "إزالة من الكشف",
                "أُزيل %s إلى قائمة المزالين، ورقمه %s صار فارغاً."
                % (name, text))

        tk.Button(win, text="إزالة من الكشف",
                  font=("Segoe UI", 12, "bold"),
                  command=do_remove).pack(pady=14)

    def _removed_window(self):
        win = self._single_window("removed")
        if win is None:
            return
        win.title("قائمة المزالين من الكشف")
        win.geometry("560x460")
        removed = self.data.removed_list()
        tk.Label(win, text="العمال المزالون من الكشف: %d" % len(removed),
                 font=("Segoe UI", 13, "bold")).pack(pady=10)
        box = tk.Listbox(win, font=("Segoe UI", 12), width=62, height=16)
        box.pack(padx=12, pady=4, fill="both", expand=True)
        for record in removed:
            box.insert("end", "%s — كان رقمه %s — أُزيل %s"
                       % (record.get("name", ""), record.get("number", ""),
                          record.get("date", "")))

        def do_restore():
            selection = box.curselection()
            if not selection:
                messagebox.showwarning("إرجاع", "اختر عاملاً من القائمة.")
                return
            pos = selection[0]
            name = removed[pos].get("name", "")
            number = self.data.restore_worker(pos)
            if number is None:
                messagebox.showwarning(
                    "إرجاع", "لا يوجد رقم فارغ في الكشف لإرجاعه إليه.")
                return
            win.destroy()
            self.refresh_grid()
            threading.Thread(target=self.bot.notify_no_shift,
                             args=(number - NUMBER_BASE,),
                             daemon=True).start()
            messagebox.showinfo(
                "إرجاع إلى الكشف",
                "أُرجع %s إلى الكشف على الرقم %d." % (name, number))

        tk.Button(win, text="↩ إرجاع المختار إلى الكشف",
                  font=("Segoe UI", 12, "bold"),
                  command=do_restore).pack(pady=12)

    def _assign_dialog(self, idx):
        win = self._single_window("assign")
        if win is None:
            return
        win.title("عامل جديد على الرقم %d" % emp_number(idx))
        win.geometry("420x220")
        tk.Label(win, text="اسم العامل الجديد للرقم %d:" % emp_number(idx),
                 font=("Segoe UI", 12)).pack(pady=(16, 4))
        var = tk.StringVar()
        tk.Entry(win, textvariable=var, width=36,
                 font=("Segoe UI", 13)).pack()

        def do_assign():
            name = var.get().strip()
            if not name:
                messagebox.showwarning("عامل جديد", "أدخل اسم العامل.")
                return
            self.data.assign(idx, name)
            # إشعار فوري لكل المشرفين المرتبطين بالعامل بلا شفت
            threading.Thread(target=self.bot.notify_no_shift,
                             args=(idx,), daemon=True).start()
            win.destroy()
            self.refresh_grid()
            self._new_worker_shift(idx, name)

        tk.Button(win, text="إضافة", font=("Segoe UI", 12, "bold"),
                  command=do_assign).pack(pady=14)


    def _shifts_window(self):
        """إدارة الشفتات من لوحة الكمبيوتر: إضافة/تعديل/أرشفة
        شفتات مخصصة بلا حد لعددها، والقياسيان للعرض فقط.
        الجمعة ثابتة للكل 2 ظهراً–12 ليلاً."""
        win = self._single_window("shifts")
        if win is None:
            return
        win.title("الشفتات")
        win.geometry("560x640")
        tk.Label(win, text="الشفتات — أضف شفتاً مختلفاً فيترتب "
                           "لحاله في الكشف والتفاصيل والصفحة والبوت",
                 font=("Segoe UI", 13, "bold"),
                 wraplength=520).pack(pady=(12, 2))
        tk.Label(win, text="الجمعة ثابتة للكل: 2 ظهراً–12 ليلاً. "
                           "الأوقات بصيغة 24 ساعة مثل 09:00، "
                           "وخروج أصغر من الدخول يعني بعد منتصف الليل.",
                 font=("Segoe UI", 10), fg="#6B7280",
                 wraplength=520).pack(pady=2)
        box = tk.Listbox(win, font=("Segoe UI", 12), width=62,
                         height=10)
        box.pack(padx=12, pady=6, fill="both", expand=True)
        state = {"defs": []}

        def refresh(select_id=None):
            state["defs"] = self.data.shift_defs(
                include_archived=True)
            box.delete(0, "end")
            for d in state["defs"]:
                count = sum(
                    1 for i, e in enumerate(self.data.employees)
                    if e.get("name", "").strip()
                    and self.data.shift_of(i) == d["id"])
                box.insert("end", "%s — %d عاملاً%s%s" % (
                    self.data.shift_def_text(d["id"]), count,
                    " — مؤرشف" if d["archived"] else "",
                    " — أضافه %s" % d["by"] if d["by"] else ""))
                if select_id == d["id"]:
                    box.selection_set("end")
            self.refresh_grid()

        def selected():
            sel = box.curselection()
            return state["defs"][sel[0]] if sel else None

        form = tk.Frame(win)
        form.pack(pady=4)
        name_var = tk.StringVar()
        two_var = tk.BooleanVar(value=False)
        vars_ = {"s1": tk.StringVar(value="09:00"),
                 "e1": tk.StringVar(value="12:00"),
                 "s2": tk.StringVar(value="16:00"),
                 "e2": tk.StringVar(value="24:00")}
        word_vars = {k: tk.StringVar() for k in vars_}

        def paint_words(*_):
            for k, var in vars_.items():
                minutes = _time_min(var.get().strip())
                word_vars[k].set(
                    shift_clock(minutes).split(" ", 1)[1]
                    if minutes is not None else "")
        for var in vars_.values():
            var.trace_add("write", paint_words)
        tk.Label(form, text="اسم الشفت:", font=("Segoe UI", 12)
                 ).grid(row=0, column=3, padx=4, pady=3)
        tk.Entry(form, textvariable=name_var, width=24,
                 font=("Segoe UI", 12)).grid(row=0, column=2,
                                             columnspan=2, pady=3)
        tk.Checkbutton(form, text="فترتان", variable=two_var,
                       font=("Segoe UI", 12)).grid(row=0, column=0)
        for row, (label, sk, ek) in enumerate(
                (("الفترة الأولى", "s1", "e1"),
                 ("الفترة الثانية", "s2", "e2")), start=1):
            tk.Label(form, text=label + " دخول:",
                     font=("Segoe UI", 12)).grid(
                         row=row, column=3, padx=4, pady=3)
            cell = tk.Frame(form)
            cell.grid(row=row, column=2, pady=3)
            tk.Entry(cell, textvariable=vars_[sk], width=9,
                     font=("Segoe UI", 12), justify="center").pack(
                         side="right")
            tk.Label(cell, textvariable=word_vars[sk], width=7,
                     font=("Segoe UI", 11), fg="#6B7280").pack(
                         side="right")
            tk.Label(form, text="خروج:", font=("Segoe UI", 12)
                     ).grid(row=row, column=1, padx=4, pady=3)
            cell = tk.Frame(form)
            cell.grid(row=row, column=0, pady=3)
            tk.Entry(cell, textvariable=vars_[ek], width=9,
                     font=("Segoe UI", 12), justify="center").pack(
                         side="right")
            tk.Label(cell, textvariable=word_vars[ek], width=7,
                     font=("Segoe UI", 11), fg="#6B7280").pack(
                         side="right")

        def fill_form(*_):
            d = selected()
            if not d:
                return
            name_var.set(d["name"])
            two_var.set(len(d["periods"]) == 2)
            for i, (sk, ek) in enumerate((("s1", "e1"),
                                          ("s2", "e2"))):
                if i < len(d["periods"]):
                    a, b = d["periods"][i]
                    vars_[sk].set("%02d:%02d" % (a // 60 % 24,
                                                 a % 60))
                    vars_[ek].set("24:00" if b % 1440 == 0 and b
                                  else "%02d:%02d" % (b // 60 % 24,
                                                      b % 60))
                else:
                    vars_[sk].set("")
                    vars_[ek].set("")
        box.bind("<<ListboxSelect>>", fill_form)

        def two_toggled(*_):
            if two_var.get():
                for k, v in (("s1", "09:00"), ("e1", "12:00"),
                             ("s2", "16:00"), ("e2", "24:00")):
                    if not vars_[k].get().strip():
                        vars_[k].set(v)
        two_var.trace_add("write", two_toggled)
        paint_words()

        def periods_input():
            periods = [[vars_["s1"].get().strip(),
                        vars_["e1"].get().strip()]]
            if two_var.get():
                periods.append([vars_["s2"].get().strip(),
                                vars_["e2"].get().strip()])
            return periods

        def add():
            shift_id, err = self.data.add_custom_shift(
                name_var.get(), periods_input(), by="المدير",
                source="البرنامج — المدير")
            if not shift_id:
                messagebox.showwarning("الشفتات", err, parent=win)
                return
            refresh(shift_id)
            self.bot_status.set("أُضيف شفت: %s ✓"
                                % self.data.shift_def_text(shift_id))
            messagebox.showinfo(
                "الشفتات", "أُضيف: %s ✓\nترتب لحاله في الكشف "
                "والتفاصيل وصفحة الحضور والبوت."
                % self.data.shift_def_text(shift_id), parent=win)

        def edit():
            d = selected()
            if not d:
                messagebox.showwarning("الشفتات", "اختر شفتاً أولاً.",
                                       parent=win)
                return
            ok, err = self.data.update_custom_shift(
                d["id"], name_var.get(), periods_input(),
                by="المدير", source="البرنامج — المدير")
            if not ok:
                messagebox.showwarning("الشفتات", err, parent=win)
                return
            refresh(d["id"])
            messagebox.showinfo(
                "الشفتات", "حُفظ: %s ✓ وينعكس على عماله من الآن."
                % self.data.shift_def_text(d["id"]), parent=win)

        def archive():
            d = selected()
            if not d:
                messagebox.showwarning("الشفتات", "اختر شفتاً أولاً.",
                                       parent=win)
                return
            if not messagebox.askyesno(
                    "أرشفة شفت",
                    "أرشفة «%s»؟ يختفي من الاختيارات ويبقى تاريخه "
                    "باسمه، ولا حذف." % d["name"], parent=win):
                return
            ok, err = self.data.archive_custom_shift(
                d["id"], by="المدير", source="البرنامج — المدير")
            if not ok:
                messagebox.showwarning("الشفتات", err, parent=win)
                return
            refresh()

        row = tk.Frame(win)
        row.pack(pady=8)
        for text, cmd in (("➕ إضافة شفت جديد", add),
                          ("حفظ تعديل المختار", edit),
                          ("أرشفة المختار", archive)):
            tk.Button(row, text=text, command=cmd,
                      font=("Segoe UI", 12, "bold")).pack(
                          side="right", padx=5)
        refresh()

    def _new_worker_shift(self, idx, name):
        win = tk.Toplevel(self)
        win.title("شفت العامل الجديد")
        win.geometry("480x420")
        tk.Label(win, text="أُضيف عامل جديد: %d — %s\nأُرسل إشعار "
                           "لكل المشرفين المرتبطين ليحددوا شفته، "
                           "أو اختره بنفسك:"
                 % (emp_number(idx), name),
                 font=("Segoe UI", 12, "bold")).pack(pady=12)
        canvas = tk.Canvas(win, highlightthickness=0)
        bar = ttk.Scrollbar(win, orient="vertical",
                            command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="left", fill="y")
        canvas.pack(fill="both", expand=True, padx=8)
        row = tk.Frame(canvas)
        canvas.create_window((0, 0), window=row, anchor="ne")
        row.bind("<Configure>", lambda _e: canvas.configure(
            scrollregion=canvas.bbox("all")))

        def choose(value):
            was_unset = self.data.shift_of(idx) is None
            self.data.set_shifts(idx, value, by="المدير")
            if was_unset:
                threading.Thread(
                    target=self.bot.delete_no_shift_alerts,
                    args=(idx, value, "المدير"), daemon=True).start()
            self.data.log("تعيين شفت رقم %d — %s: %s"
                          % (emp_number(idx), name,
                             self.data.shift_name(value)))
            self.bot_status.set("حُفظ شفت %s: %s ✓"
                                % (name, self.data.shift_name(value)))
            win.destroy()

        for i, d in enumerate(self.data.shift_defs()):
            tk.Button(row, text=self.data.shift_def_text(d["id"]),
                      font=("Segoe UI", 12, "bold"),
                      command=lambda v=d["id"]: choose(v)).grid(
                          row=i // 2, column=1 - i % 2,
                          padx=6, pady=5, sticky="ew")
        tk.Button(win, text="لاحقاً", command=win.destroy).pack(pady=10)

    def _settled_window(self):
        win = self._single_window("settled")
        if win is None:
            return
        win.title("خانة التصفية")
        win.geometry("520x420")
        settled = self.data.settled_list()
        tk.Label(win, text="العمال المصفّون: %d" % len(settled),
                 font=("Segoe UI", 13, "bold")).pack(pady=10)
        box = tk.Listbox(win, font=("Segoe UI", 12), width=58, height=18)
        box.pack(padx=12, pady=4, fill="both", expand=True)
        for record in settled:
            box.insert("end", "%s — كان رقمه %s — صُفّي %s"
                       % (record.get("name", ""), record.get("number", ""),
                          record.get("date", "")))


    def _violation_dialog(self, idx, day, kind=None):
        """مخالفة/إنذار/خصم من اللوحة بملاحظة إلزامية، وإلغاء
        مسجل بتأكيد. kind محدد من قائمة الخلية أو يُختار هنا."""
        if self._period_locked() and not self._unlock_period():
            return
        emp = self.data.employees[idx]
        win = tk.Toplevel(self)
        win.title("المخالفات والإنذارات والخصميات")
        win.geometry("520x560")
        win.transient(self)
        tk.Label(win, text="%d — %s — يوم %d"
                 % (emp_number(idx), emp["name"], day),
                 font=("Segoe UI", 13, "bold")).pack(pady=(12, 4))
        kind_var = tk.StringVar(value=kind or "violation")
        row = tk.Frame(win)
        row.pack(pady=4)
        for label, value in (("⚠️ مخالفة", "violation"),
                             ("📄 إنذار", "warning"),
                             ("💸 خصم بمبلغ", "deduction")):
            tk.Radiobutton(row, text=label, value=value,
                           variable=kind_var,
                           font=("Segoe UI", 12, "bold")).pack(
                               side="right", padx=6)
        tk.Label(win, text="الملاحظة (السبب) — إلزامية:",
                 font=("Segoe UI", 11, "bold")).pack(pady=(10, 2))
        note_entry = tk.Entry(win, font=("Segoe UI", 13), width=44,
                              justify="right")
        note_entry.pack(padx=12)
        tk.Label(win, text="مبلغ الخصم بالريال (للخصم فقط):",
                 font=("Segoe UI", 11, "bold")).pack(pady=(10, 2))
        amount_entry = tk.Entry(win, font=("Segoe UI", 13), width=18,
                                justify="center")
        amount_entry.pack()

        def save():
            note = note_entry.get().strip()
            if len(note) < 2:
                messagebox.showwarning(
                    "المخالفات", "الملاحظة إلزامية: اكتب السبب.",
                    parent=win)
                return
            amount = None
            if kind_var.get() == "deduction":
                amount = parse_amount(amount_entry.get())
                if amount is None:
                    messagebox.showwarning(
                        "المخالفات",
                        "المبلغ غير صحيح. اكتب مبلغ الخصم "
                        "بالريال، مثل 150.", parent=win)
                    return
            try:
                record = self.data.add_violation(
                    idx, day, kind_var.get(), note, amount=amount,
                    by="البرنامج", source="البرنامج",
                    date=period_date(self.data.year, self.data.month,
                                     day),
                    time_text=datetime.datetime.now().strftime(
                        "%H:%M"))
            except SaveError:
                messagebox.showwarning(
                    "المخالفات", "⚠️ لم يُحفظ، أعد المحاولة.",
                    parent=win)
                return
            if record is None:
                messagebox.showwarning(
                    "المخالفات", "لم يُسجل: تحقق من الملاحظة "
                    "والمبلغ.", parent=win)
                return
            win.destroy()
            self.refresh_grid()
            messagebox.showinfo(
                "المخالفات", "سُجّل: %s ✓" % violation_text(
                    emp_number(idx), emp["name"], record))

        tk.Button(win, text="تسجيل", font=("Segoe UI", 13, "bold"),
                  command=save).pack(pady=12)
        items = violations_of(emp)
        if items:
            tk.Label(win, text="المسجل هذا الشهر — اختر للإلغاء:",
                     font=("Segoe UI", 11, "bold")).pack(pady=(6, 2))
            box = tk.Listbox(win, font=("Segoe UI", 11), width=62,
                             height=6)
            box.pack(padx=12, fill="x")
            for item in items:
                box.insert("end", violation_text(
                    emp_number(idx), emp["name"], item))

            def cancel():
                sel = box.curselection()
                if not sel:
                    messagebox.showwarning(
                        "المخالفات", "اختر المسجل المراد إلغاؤه.",
                        parent=win)
                    return
                item = items[sel[0]]
                label = violation_text(emp_number(idx), emp["name"],
                                       item)
                if not messagebox.askyesno(
                        "تأكيد الإلغاء", "تأكيد إلغاء: %s؟" % label,
                        parent=win):
                    return
                self.data.cancel_violation(
                    idx, item.get("id"), by="البرنامج",
                    source="البرنامج")
                win.destroy()
                self.refresh_grid()
                messagebox.showinfo("المخالفات",
                                    "أُلغي: %s ✓" % label)

            tk.Button(win, text="إلغاء المختار",
                      font=("Segoe UI", 12, "bold"),
                      command=cancel).pack(pady=8)
        tk.Button(win, text="إغلاق", command=win.destroy).pack(pady=4)

    def _details_window(self):
        """تفاصيل التحضير: جدول يوم واحد، لون خلية كل وقت
        (دخول1/خروج1/دخول2/خروج2) بلون مشرفه مع مفتاح ألوان
        ظاهر (الشكل 5 المعتمد)، وعلامة (معدّل) ومن عدّله وسببه."""
        win = self._single_window("details")
        if win is None:
            return
        win.title("تفاصيل التحضير — لون كل وقت بلون مشرفه")
        win.geometry("1240x680")
        days = period_days(self.data.year, self.data.month)
        today = datetime.date.today().day
        day_var = tk.IntVar(value=today if today in days else days[-1])
        top = tk.Frame(win)
        top.pack(fill="x", padx=10, pady=(8, 2))
        tk.Label(top, text="اليوم:", font=("Segoe UI", 12, "bold")
                 ).pack(side="right", padx=4)
        for d in days:
            tk.Radiobutton(top, text=str(d), value=d, variable=day_var,
                           command=lambda: fill(),
                           font=("Segoe UI", 10)).pack(side="right")
        legend = tk.Frame(win)
        legend.pack(fill="x", padx=10, pady=(2, 6))
        frame = tk.Frame(win)
        frame.pack(fill="both", expand=True, padx=10, pady=4)
        canvas = tk.Canvas(frame, bg="white", highlightthickness=0)
        vbar = tk.Scrollbar(frame, orient="vertical",
                            command=canvas.yview)
        hbar = tk.Scrollbar(frame, orient="horizontal",
                            command=canvas.xview)
        canvas.configure(yscrollcommand=vbar.set,
                         xscrollcommand=hbar.set)
        vbar.pack(side="left", fill="y")
        hbar.pack(side="bottom", fill="x")
        canvas.pack(side="right", fill="both", expand=True)
        totals = tk.Label(win, text="", font=("Segoe UI", 12, "bold"),
                          fg="#B45309")
        totals.pack(pady=6)
        # الأعمدة من اليمين: الرقم، الاسم، الأوقات الأربعة،
        # النتيجة، التأخير، السبب، آخر مشرف
        columns = (("number", "الرقم", 58), ("name", "الاسم", 190),
                   ("in1", "دخول 1", 102), ("out1", "خروج 1", 102),
                   ("in2", "دخول 2", 102), ("out2", "خروج 2", 102),
                   ("result", "النتيجة", 112), ("late", "التأخير", 74),
                   ("reason", "السبب ومن عدّل", 252),
                   ("supervisor", "آخر مشرف", 106))
        total_w = sum(w for _k, _t, w in columns)

        def wrap(text, width, font_size=10):
            """لفّ نص عربي على أسطر بعرض الخلية تقريباً."""
            text = str(text or "")
            if not text:
                return [""]
            per = max(8, int(width / (font_size * 0.62)))
            lines, current = [], ""
            for word in text.split():
                trial = (current + " " + word).strip()
                if len(trial) > per and current:
                    lines.append(current)
                    current = word
                else:
                    current = trial
            if current:
                lines.append(current)
            return lines or [""]

        def fill():
            day = str(day_var.get())
            canvas.delete("all")
            for child in legend.winfo_children():
                child.destroy()
            late_count = late_minutes = 0
            entries = []
            legend_names = []
            for i, emp in enumerate(self.data.employees):
                name = emp.get("name", "").strip()
                if not name:
                    continue
                punches = emp.get("punches", {}).get(day, {})
                status = emp.get("days", {}).get(day, "")
                late = (punches.get("late1_min", 0)
                        + punches.get("late2_min", 0))
                if late:
                    late_count += 1
                    late_minutes += late
                exc = night_exception_of(emp, int(day))
                sched = day_schedule_of(emp, int(day))
                result = ("✓ حاضر كامل" if status == "حاضر" else
                          "½ نصف دوام" if status == "نصف دوام" else
                          status or "—")
                absence_note = shift_absence_text(emp, int(day))
                if absence_note:
                    result += " — " + absence_note
                if exc:
                    result = "🌙 " + result
                elif sched:
                    result = "◷ " + result
                supervisor = supervisor_name_of(emp, day)
                cells = {}
                off_slots = {e["slot"] for e in
                             self.data.off_shift_entries(i, int(day))}
                for slot in PUNCH_SLOTS:
                    source = punch_by_of(emp, day, slot)
                    edited = punch_edited_of(emp, day, slot)
                    text = (arabic_clock(punches[slot])
                            if punches.get(slot) else "—")
                    if punches.get(slot) and edited:
                        text += "\n(معدّل)"
                    if slot in off_slots:
                        text = "⚠ " + text + "\nفي غير دوامه"
                    cells[slot] = (text, "#FECACA"
                                   if slot in off_slots else
                                   punch_slot_color(source)
                                   if punches.get(slot) else None)
                    who = punch_supervisor_name(source)
                    if punches.get(slot) and who and \
                            who not in legend_names:
                        legend_names.append(who)
                if supervisor and supervisor not in legend_names:
                    legend_names.append(supervisor)
                reason_parts = []
                exit_reason = emp.get("exit_reasons", {}).get(day, "")
                if exit_reason:
                    who = punch_supervisor_name(
                        (emp.get("exit_reason_by") or {}).get(day, ""))
                    reason_parts.append(
                        exit_reason + (" — كتبه %s" % who if who else ""))
                if leave_of(emp, int(day)):
                    reason_parts.append(leave_text(
                        leave_of(emp, int(day)), with_by=True))
                reason_parts.append(today_exception_text(
                    emp, int(day), with_by=True))
                reason_parts.append(shift_absence_text(
                    emp, int(day), with_by=True))
                reason_parts.append(self.data.pending_shift_note(i))
                reason_parts += [violation_text(emp_number(i), name, it)
                                 for it in violations_of(emp, int(day))]
                reason_parts += [correction_text(emp_number(i), name, it)
                                 for it in corrections_of(emp, day)]
                for slot in PUNCH_SLOTS:
                    edited = punch_edited_of(emp, day, slot)
                    if edited and not corrections_of(emp, day):
                        label = {"in1": "دخول 1", "out1": "خروج 1",
                                 "in2": "دخول 2",
                                 "out2": "خروج 2"}[slot]
                        reason_parts.append(
                            "%s معدّل بواسطة %s، السبب: %s"
                            % (label, edited.get("by") or "البرنامج",
                               edited.get("reason") or "—"))
                reason = " | ".join(p for p in reason_parts if p) or "—"
                values = {
                    "number": str(emp_number(i)),
                    "name": ("⚠️ " + name
                             if violation_count(emp) else name),
                    "result": result,
                    "late": ("%d دقيقة" % late) if late else "—",
                    "reason": reason,
                    "supervisor": supervisor or "—",
                }
                entries.append((self.data.shift_of(i), values, cells,
                                bool(late), status,
                                bool(leave_of(emp, int(day)))))
            # مفتاح الألوان ظاهر دائماً فوق الجدول
            tk.Label(legend, text="مفتاح ألوان المشرفين:",
                     font=("Segoe UI", 11, "bold")).pack(
                         side="right", padx=4)
            for who in legend_names:
                color = punch_slot_color(
                    who if who in ("البرنامج", "لوحة الجوال")
                    else "البوت — " + who) or "#FFFFFF"
                tk.Label(legend, text=who, bg=color,
                         font=("Segoe UI", 11, "bold"),
                         padx=12, pady=2, relief="solid",
                         borderwidth=1).pack(side="right", padx=3)
            tk.Label(legend, text="أحمر = دخول في غير دوامه",
                     bg="#FECACA", fg="#DC2626",
                     font=("Segoe UI", 10, "bold"), padx=10,
                     pady=2, relief="solid", borderwidth=1).pack(
                         side="right", padx=3)
            tk.Label(legend, text="أبيض = مشرف الخانة غير معروف",
                     bg="white", font=("Segoe UI", 10), padx=10,
                     pady=2, relief="solid", borderwidth=1).pack(
                         side="right", padx=3)
            # رسم الجدول خلية خلية حتى يتلون كل وقت وحده
            y = 0
            header_h = 34
            x_right = total_w
            for _key, title, width in columns:
                canvas.create_rectangle(
                    x_right - width, y, x_right, y + header_h,
                    fill="#E2E8F0", outline="#94A3B8")
                canvas.create_text(
                    x_right - width / 2, y + header_h / 2, text=title,
                    font=("Segoe UI", 11, "bold"))
                x_right -= width
            y += header_h
            grouped = []
            for d in self.data.shift_defs(include_archived=True):
                g = [e for e in entries if e[0] == d["id"]]
                if g:
                    grouped.append((self.data.shift_def_text(d["id"]),
                                    g))
            unset = [e for e in entries if e[0] is None]
            if unset:
                grouped.append(("لم يُحدد شفته", unset))
            for title, group in grouped:
                canvas.create_rectangle(
                    0, y, total_w, y + 30, fill="#DBEAFE",
                    outline="#94A3B8")
                canvas.create_text(
                    total_w - 12, y + 15, anchor="e",
                    text="%s (%d)" % (title, len(group)),
                    font=("Segoe UI", 11, "bold"))
                y += 30
                for _shift, values, cells, late, status, on_leave in group:
                    reason_lines = wrap(values["reason"], 252 - 14)
                    name_lines = wrap(values["name"], 190 - 14, 11)
                    row_h = max(36, 18 * max(len(reason_lines),
                                             len(name_lines)) + 12)
                    row_bg = ("#BFDBFE" if on_leave else
                              "#BBF7D0" if status == "حاضر" else
                              "#FEF3C7" if status == "نصف دوام"
                              else "white")
                    x_right = total_w
                    for key, _title, width in columns:
                        if key in PUNCH_SLOTS:
                            text, color = cells[key]
                            bg = color or "white"
                        else:
                            text = values[key]
                            bg = ("#FED7AA" if key == "late" and late
                                  else row_bg)
                        canvas.create_rectangle(
                            x_right - width, y, x_right, y + row_h,
                            fill=bg, outline="#CBD5E1")
                        if key in ("name", "reason"):
                            lines = (name_lines if key == "name"
                                     else reason_lines)
                            for li, line in enumerate(lines):
                                canvas.create_text(
                                    x_right - 8,
                                    y + row_h / 2
                                    + (li - (len(lines) - 1) / 2) * 18,
                                    anchor="e", text=line,
                                    font=("Segoe UI", 10,
                                          "bold" if key == "name"
                                          else "normal"))
                        else:
                            canvas.create_text(
                                x_right - width / 2, y + row_h / 2,
                                text=text,
                                font=("Segoe UI", 10,
                                      "bold" if key in (
                                          "number", "result",
                                          "supervisor") or
                                      key in PUNCH_SLOTS
                                      else "normal"),
                                fill="#B45309" if key == "late"
                                and late else "black")
                        x_right -= width
                    y += row_h
            canvas.configure(scrollregion=(0, 0, total_w, y))
            canvas.xview_moveto(1.0)
            canvas.yview_moveto(0)
            _vlines, _vtotal = self.data.violations_report()
            totals.config(
                text="إجمالي التأخيرات يوم %s: %d عاملاً — "
                     "مجموعها %d دقيقة | مخالفات الشهر %d — "
                     "مجموع خصميات الشهر %s ريال"
                     % (day, late_count, late_minutes,
                        len(_vlines), amount_text(_vtotal)))

        def wheel(event):
            canvas.yview_scroll(
                -1 if event.delta > 0 else 1, "units")
        canvas.bind("<MouseWheel>", wheel)
        win.bind("<MouseWheel>", wheel)
        fill()


    def _toggle_view(self):
        self.official = not self.official
        if self.official:
            self.ROW_H, self.DAY_W = 28, 36
            self.view_button.config(text="تفاصيل التحضير")
        else:
            self.ROW_H, self.DAY_W = 64, 78
            self.view_button.config(text="الكشف الرسمي")
        self.refresh_grid()

    def _clear_month(self):
        period = "%d/%d" % (self.data.month, self.data.year)
        if not messagebox.askyesno(
                "مسح تفاصيل الشهر",
                "سيُمسح تحضير الشهر %s كاملاً: الحالات والأوقات "
                "والدخول والخروج والتأخيرات لكل العمال.\n"
                "أسماء العمال وأرقامهم وشفتاتهم تبقى.\n"
                "هل أنت متأكد؟" % period):
            return
        if not messagebox.askyesno(
                "تأكيد أخير",
                "تأكيد أخير: مسح تفاصيل شهر %s كاملة ولا يمكن "
                "التراجع؟" % period):
            return
        for emp in self.data.employees:
            emp["days"] = {}
            emp["times"] = {}
            emp["punches"] = {}
            emp.pop("punch_by", None)
            emp.pop("punch_edited", None)
            emp.pop("exit_reason_by", None)
            emp["marked_by"] = {}
            emp["corrections"] = {}
            emp["night_exceptions"] = {}
            emp["day_schedules"] = {}
            emp.pop("shift_absences", None)
            emp.pop("violations", None)
            emp.pop("notes", None)
            emp.pop("leaves", None)
            emp.pop("leave_days", None)
            emp["exit_reasons"] = {}
        self.data.save()
        self.data.log("مسح تفاصيل الشهر %s كاملة بأمر المدير" % period)
        self.refresh_grid()
        self.bot_status.set("مُسحت تفاصيل شهر %s كاملة ✓" % period)

    def _manual_update(self):
        self._update_manual = True
        self.bot_status.set("جارٍ فحص التحديث من GitHub...")
        threading.Thread(target=self._update_worker, daemon=True).start()

    def _adopt_previous(self):
        if not messagebox.askyesno(
                "اعتماد ترتيب الشهر السابق",
                "سيعتمد هذا الكشف عمال وترتيب الشهر السابق كما "
                "حذفت وأزلت ورتبت فيه، وحضور كل عامل يتبع اسمه.\n"
                "أكمل؟"):
            return
        count = self.data.adopt_previous_roster()
        self.refresh_grid()
        self.bot_status.set(
            "اعتُمد ترتيب الشهر السابق: %d عاملاً ✓" % count)

    def _compact_workers(self):
        if not messagebox.askyesno(
                "ترتيب العمال",
                "سيصعد العمال وتُضغط الخانات الفارغة إلى الأسفل، "
                "وأرقامهم تصير متسلسلة من 1001.\n"
                "تنبيه: رقم العامل قد يتغير، فكرته المطبوعة برقمه "
                "القديم لن تطابق رقمه الجديد.\nأكمل؟"):
            return
        count = self.data.compact()
        self.refresh_grid()
        self.bot_status.set("رُتّب العمال: %d عاملاً بأرقام متسلسلة ✓"
                            % count)

    def _refresh_all(self):
        self.data.switch(self.data.year, self.data.month)
        self.refresh_grid()
        self.bot_status.set("تم تحديث الكشف من ملف البيانات ✓")

    def _add_worker(self):
        idx = self.data.first_empty()
        if idx is None:
            messagebox.showwarning("إضافة عامل",
                                   "كل الأرقام من 1001 إلى 1100 ممتلئة.")
            return
        self._assign_dialog(idx)

    def _edit_dialog(self, idx=None):
        # الضغط على اسم آخر يلغي صفحة العامل الأول ويظهر الثاني مكانه
        old = getattr(self, "_open_windows", {}).get("edit")
        if old is not None:
            try:
                if old.winfo_exists():
                    old.destroy()
            except Exception:
                pass
            self._open_windows.pop("edit", None)
        win = self._single_window("edit")
        if win is None:
            return
        win.title("تعديل / تحريك عامل")
        win.geometry("460x500")
        tk.Label(win, text="رقم العامل (1001 إلى 1100):",
                 font=("Segoe UI", 12)).pack(pady=(14, 2))
        number_var = tk.StringVar(
            value=str(emp_number(idx)) if idx is not None else "")
        tk.Entry(win, textvariable=number_var, width=16,
                 font=("Segoe UI", 14), justify="center").pack()
        tk.Label(win, text="الاسم:", font=("Segoe UI", 12)).pack(pady=(12, 2))
        name_var = tk.StringVar(
            value=self.data.employees[idx].get("name", "")
            if idx is not None else "")
        tk.Entry(win, textvariable=name_var, width=38,
                 font=("Segoe UI", 13)).pack()

        def current_idx():
            text = number_var.get().strip()
            if not text.isdigit():
                messagebox.showwarning("تعديل", "أدخل رقم العامل.")
                return None
            pos = int(text) - NUMBER_BASE
            if not (0 <= pos < len(self.data.employees)):
                messagebox.showwarning("تعديل", "لا يوجد رقم بهذا الرقم.")
                return None
            return pos

        def load_name(*_):
            pos = current_idx()
            if pos is not None:
                name_var.set(self.data.employees[pos].get("name", ""))
                shifts_var.set(self.data.shift_of(pos) or 1)

        tk.Button(win, text="عرض الاسم", command=load_name).pack(pady=6)
        shifts_var = tk.IntVar(value=int(
            self.data.employees[idx].get("shifts", 1) or 1)
            if idx is not None else 1)
        shift_row = tk.Frame(win)
        shift_row.pack(pady=4)
        tk.Label(shift_row, text="الشفتات:",
                 font=("Segoe UI", 12)).pack(side="right", padx=4)
        def save_shifts():
            text = number_var.get().strip()
            if not text.isdigit():
                return
            pos = int(text) - NUMBER_BASE
            if 0 <= pos < len(self.data.employees) and self.data.employees[
                    pos].get("name", "").strip():
                was_unset = self.data.shift_of(pos) is None
                label = (self.data.shift_name(shifts_var.get()))
                name = self.data.employees[pos]["name"]
                if not was_unset:
                    ans = messagebox.askyesnocancel(
                        "تغيير الشفت",
                        "%d — %s\nشفته الحالي: %s\nيصير %s من اليوم؟"
                        "\n\nنعم: من اليوم\nلا: من بكرة (اليوم يبقى "
                        "على شفته القديم)\nإلغاء: لا تغيير"
                        % (emp_number(pos), name,
                           self.data.shift_label(pos), label),
                        parent=win)
                    if ans is None:
                        shifts_var.set(self.data.shift_of(pos) or 1)
                        return
                    if ans is False:
                        eff = (datetime.date.today()
                               + datetime.timedelta(days=1))
                        self.data.set_pending_shift(
                            pos, shifts_var.get(), by="المدير",
                            effective=eff)
                        self.data.log(
                            "تغيير شفت رقم %d — %s إلى %s يسري من "
                            "بكرة %d/%d، واليوم على شفته القديم"
                            % (emp_number(pos), name, label,
                               eff.day, eff.month),
                            source="البرنامج — المدير")
                        self.bot_status.set(
                            "حُفظ %s: يصير %s من بكرة ✓"
                            % (name, label))
                        self.refresh_grid()
                        return
                self.data.set_shifts(pos, shifts_var.get(), by="المدير")
                if was_unset:
                    threading.Thread(
                        target=self.bot.delete_no_shift_alerts,
                        args=(pos, shifts_var.get(), "المدير"),
                        daemon=True).start()
                self.data.log("ضبط شفتات رقم %d — %s: %s من اليوم"
                              % (emp_number(pos), name, label))
                self.bot_status.set("حُفظ %s: %s من اليوم ✓"
                                    % (name, label))
                self.refresh_grid()

        shift_defs = self.data.shift_defs()
        shift_combo = ttk.Combobox(
            shift_row, state="readonly", width=34,
            font=("Segoe UI", 12),
            values=[self.data.shift_def_text(d["id"])
                    for d in shift_defs])
        current_pos = next(
            (i for i, d in enumerate(shift_defs)
             if d["id"] == shifts_var.get()), 0)
        shift_combo.current(current_pos)
        shift_combo.pack(side="right", padx=4)

        def combo_chosen(_event=None):
            shifts_var.set(
                shift_defs[shift_combo.current()]["id"])
            save_shifts()
        shift_combo.bind("<<ComboboxSelected>>", combo_chosen)

        def save_name():
            pos = current_idx()
            if pos is None:
                return
            if not name_var.get().strip():
                messagebox.showwarning("تعديل", "الاسم فارغ؛ للتصفية "
                                       "استخدم زر تصفية عامل.")
                return
            was_unset = self.data.shift_of(pos) is None
            old_name = self.data.employees[pos].get("name", "").strip()
            if was_unset or self.data.shift_of(pos) != shifts_var.get():
                self.data.set_shifts(pos, shifts_var.get(), by="المدير")
            if was_unset:
                threading.Thread(
                    target=self.bot.delete_no_shift_alerts,
                    args=(pos, shifts_var.get(), "المدير", old_name),
                    daemon=True).start()
            self.data.rename(pos, name_var.get())
            self.refresh_grid()
            messagebox.showinfo(
                "تعديل", "تم حفظ الاسم والشفتات: %s."
                % (self.data.shift_name(shifts_var.get())))
            win.destroy()

        def move(delta):
            pos = current_idx()
            if pos is None:
                return
            other = pos + delta
            if not (0 <= other < len(self.data.employees)):
                messagebox.showwarning("تحريك", "لا يمكن التحريك أكثر.")
                return
            self.data.swap(pos, other)
            number_var.set(str(emp_number(other)))
            self.refresh_grid()

        tk.Button(win, text="حفظ الاسم", font=("Segoe UI", 12, "bold"),
                  command=save_name).pack(pady=6)

        def open_leave():
            pos = current_idx()
            if pos is None:
                return
            if not self.data.employees[pos].get("name", "").strip():
                messagebox.showwarning("إجازة", "الخانة فارغة أصلاً.")
                return
            days = period_days(self.data.year, self.data.month)
            today_day = datetime.date.today().day
            self._leave_dialog(
                pos, today_day if today_day in days else days[0])

        tk.Button(win, text="إجازة", font=("Segoe UI", 12, "bold"),
                  fg="#1D4ED8", command=open_leave).pack(pady=6)
        row = tk.Frame(win)
        row.pack(pady=6)
        tk.Button(row, text="تحريك لأعلى ▲",
                  command=lambda: move(-1)).pack(side="right", padx=4)
        tk.Button(row, text="تحريك لأسفل ▼",
                  command=lambda: move(1)).pack(side="right", padx=4)
        def delete_name():
            pos = current_idx()
            if pos is None:
                return
            name = self.data.employees[pos].get("name", "").strip()
            if not name:
                messagebox.showwarning("حذف الاسم", "الخانة فارغة أصلاً.")
                return
            if not messagebox.askyesno(
                    "حذف الاسم",
                    "حذف اسم رقم %d — %s؟\nسيصير رقمه فارغاً متاحاً "
                    "لعامل آخر، دون نقله إلى خانة التصفية."
                    % (emp_number(pos), name)):
                return
            self.data.delete_name(pos)
            self.refresh_grid()
            messagebox.showinfo("حذف الاسم", "تم حذف الاسم.")
            win.destroy()

        def remove_from_sheet():
            pos = current_idx()
            if pos is None:
                return
            name = self.data.employees[pos].get("name", "").strip()
            if not name:
                messagebox.showwarning("إزالة من الكشف",
                                       "الخانة فارغة أصلاً.")
                return
            if not messagebox.askyesno(
                    "إزالة من الكشف",
                    "إزالة رقم %d — %s من الكشف؟\nسيوضع في قائمة "
                    "المزالين إلى أن ترجعه، ورقمه يصير فارغاً."
                    % (emp_number(pos), name)):
                return
            self.data.remove_worker(pos)
            self.refresh_grid()
            messagebox.showinfo("إزالة من الكشف",
                                "أُزيل %s ووُضع في قائمة المزالين." % name)
            win.destroy()

        tk.Button(win, text="إزالة من الكشف", fg="#B45309",
                  font=("Segoe UI", 12, "bold"),
                  command=remove_from_sheet).pack(pady=6)
        tk.Button(win, text="🗑 حذف الاسم", fg="#B91C1C",
                  font=("Segoe UI", 12, "bold"),
                  command=delete_name).pack(pady=6)
        tk.Label(win, text="التحريك يبدّل رقم العامل ومكانه مع الخانة "
                           "المجاورة، وتحضيره ينتقل معه.",
                 font=("Segoe UI", 11), fg="#6B7280").pack(pady=8)

    def _default_name(self, ext):
        return "كشف-الأجانب-%d-%02d.%s" % (self.data.year, self.data.month,
                                            ext)

    def _save_excel(self):
        path = filedialog.asksaveasfilename(
            title="حفظ الكشف Excel", defaultextension=".xlsx",
            initialfile=self._default_name("xlsx"),
            filetypes=[("Excel", "*.xlsx")])
        if not path:
            return
        try:
            export_excel(
                self.data.employees, self.data.year,
                self.data.month, path,
                shift_groups=[(
                    self.data.shift_def_text(d["id"]) if d
                    else "لم يُحدد شفته", g)
                    for d, g in self.data.shift_groups()])
        except Exception as exc:
            messagebox.showerror("Excel", "لم يُحفظ الملف.\n%s" % exc)
            return
        messagebox.showinfo("Excel", "تم حفظ الكشف:\n%s" % path)

    def _pdf_in_background(self, path, then_print=False):
        # إنتاج PDF في خيط مستقل حتى لا يعلّق البرنامج أثناء التحويل
        self.bot_status.set("جارٍ تجهيز PDF… البرنامج يعمل، انتظر قليلاً")
        if not hasattr(self, "_pdf_queue"):
            self._pdf_queue = queue.Queue()

        def work():
            try:
                export_pdf(
                    self.data.employees, self.data.year,
                    self.data.month, path,
                    shift_groups=[(
                        self.data.shift_def_text(d["id"]) if d
                        else "لم يُحدد شفته", g)
                        for d, g in self.data.shift_groups()])
            except Exception as exc:
                self._pdf_queue.put(("error", str(exc)))
                return

            def done():
                self.bot_status.set("تم تجهيز PDF: %s" % path)
                if then_print:
                    try:
                        os.startfile(path, "print")  # ويندوز
                    except Exception:
                        try:
                            os.startfile(path)
                        except Exception as exc:
                            messagebox.showerror(
                                "طباعة",
                                "حُفظ PDF ولم تُفتح الطباعة:\n%s\n%s"
                                % (path, exc))
                else:
                    messagebox.showinfo("PDF", "تم حفظ الكشف:\n%s" % path)
            self._pdf_queue.put(("done", done))

        threading.Thread(target=work, daemon=True).start()

    def _save_pdf(self):
        path = filedialog.asksaveasfilename(
            title="حفظ الكشف PDF", defaultextension=".pdf",
            initialfile=self._default_name("pdf"),
            filetypes=[("PDF", "*.pdf")])
        if path:
            self._pdf_in_background(path)

    def _print_pdf(self):
        path = os.path.join(tempfile.gettempdir(),
                            self._default_name("pdf"))
        self._pdf_in_background(path, then_print=True)

    def _log_window(self):
        win = self._single_window("log")
        if win is None:
            return
        win.title("سجل الإصدار الثاني — تفاصيل العرض")
        win.geometry("1080x620")
        entries = list(reversed(self.data.log_list()))
        tk.Label(win, text="السجل: %d عملية — الأحدث أولاً" % len(entries),
                 font=("Segoe UI", 13, "bold")).pack(pady=8)
        search_var = tk.StringVar()
        tk.Entry(win, textvariable=search_var, width=44,
                 font=("Segoe UI", 12)).pack(pady=4)
        filter_var = tk.StringVar(value="الكل")
        filters = tk.Frame(win)
        filters.pack(pady=4)
        for name in ("الكل", "تحضير", "دخول وخروج", "تأخير", "مشرفون",
                     "شفتات", "تصفية وإزالة"):
            tk.Radiobutton(filters, text=name, value=name,
                           variable=filter_var,
                           command=lambda: fill(),
                           font=("Segoe UI", 11)).pack(side="right", padx=6)
        columns = ("time", "worker", "day", "event", "clock", "late",
                   "supervisor")
        tree = ttk.Treeview(win, columns=columns, show="headings",
                            height=24)
        headings = {"time": "توقيت العملية", "worker": "العامل",
                    "day": "اليوم", "event": "التحضير / الحدث",
                    "clock": "وقت الدخول والخروج", "late": "التأخير",
                    "supervisor": "المشرف / المصدر"}
        widths = {"time": 150, "worker": 230, "day": 80, "event": 260,
                  "clock": 170, "late": 110, "supervisor": 170}
        for col in reversed(columns):
            tree.heading(col, text=headings[col])
            tree.column(col, width=widths[col], anchor="center")
        tree.pack(padx=12, pady=6, fill="both", expand=True)
        tree.tag_configure("late", background="#FED7AA")
        tree.tag_configure("entry", background="#BBF7D0")
        tree.tag_configure("exit", background="#BFDBFE")

        def category(action):
            if "متأخر" in action or "تأخر" in action:
                return "تأخير"
            if "دخول" in action or "خروج" in action:
                return "دخول وخروج"
            if "مشرف" in action:
                return "مشرفون"
            if "شفت" in action:
                return "شفتات"
            if "تصفية" in action or "إزالة" in action or "حذف" in action:
                return "تصفية وإزالة"
            return "تحضير"

        def fill(*_):
            query = normalize(search_var.get())
            wanted = filter_var.get()
            for row in tree.get_children():
                tree.delete(row)
            for entry in entries:
                action = entry.get("action", "")
                source = entry.get("source", "")
                line = "%s %s %s" % (entry.get("time", ""), source, action)
                if query and query not in normalize(line):
                    continue
                if wanted != "الكل" and category(action) != wanted:
                    continue
                worker = ""
                match = re.search(r"رقم (\d+) — ([^:،]+)", action)
                if match:
                    worker = "%s — %s" % (match.group(1),
                                          match.group(2).strip())
                day_match = re.search(r"يوم (\d+)", action)
                clock_match = re.search(
                    r"الساعة (\d{1,2}:\d{2})", action)
                late_match = re.search(r"(\d+) دقيقة", action)
                tag = ("late" if late_match else
                       "entry" if "دخول" in action else
                       "exit" if "خروج" in action else "")
                tree.insert("", "end", tags=(tag,), values=(
                    entry.get("time", ""), worker or "—",
                    day_match.group(1) if day_match else "—",
                    action,
                    clock_match.group(1) if clock_match else "—",
                    (late_match.group(1) + " دقيقة")
                    if late_match else "—",
                    source or "البرنامج"))

        search_var.trace_add("write", fill)
        fill()

    # ---- إعدادات البوت الخاص ----
    def _supervisors_window(self):
        win = self._single_window("supervisors")
        if win is None:
            return
        win.title("خانة المشرفين")
        win.geometry("560x620")
        supervisors = self.bot.settings.get("supervisors", [])
        names = self.bot.settings.get("names", {})
        tk.Label(win, text="المشرفون المرتبطون بالبوت: %d"
                 % len(supervisors),
                 font=("Segoe UI", 13, "bold")).pack(pady=10)
        box = tk.Listbox(win, font=("Segoe UI", 12), width=56, height=16)
        box.pack(padx=12, pady=4, fill="both", expand=True)
        for chat_id in supervisors:
            label = names.get(str(chat_id)) or "مشرف"
            perm = (" — ✓ صلاحية التحضير الكامل"
                    if self.bot.has_bulk(chat_id) else "")
            if self.bot.has_names(chat_id) and \
                    not self.bot.is_manager(chat_id):
                perm += " — ✓ صلاحية التحضير بالأسماء"
            if self.bot.has_webapp(chat_id) and \
                    not self.bot.is_manager(chat_id):
                perm += " — ✓ صلاحية صفحة الحضور"
            crown = " 👑 المدير" if self.bot.is_manager(chat_id) else ""
            box.insert("end", "%s%s — %s (لونه في الكشف)%s"
                       % (label, crown, chat_id, perm))
            color = supervisor_color("البوت — %s" % label)
            if color:
                box.itemconfig("end", bg=color)
        if not supervisors:
            box.insert("end", "لا يوجد مشرف مرتبط بعد؛ يرتبط المشرف "
                              "بإرسال كود المشرفين إلى البوت.")

        def remove_selected():
            selection = box.curselection()
            if not selection or not supervisors:
                messagebox.showwarning("المشرفون", "اختر مشرفاً من القائمة.")
                return
            chat_id = supervisors[selection[0]]
            label = names.get(str(chat_id)) or chat_id
            if not messagebox.askyesno(
                    "المشرفون", "إلغاء ربط المشرف %s بالبوت؟" % label):
                return
            self.bot.settings["supervisors"] = [
                c for c in supervisors if c != chat_id]
            self.bot.settings["bulk_permission"] = [
                c for c in self.bot.settings.get("bulk_permission", [])
                if c != chat_id]
            self.bot.settings["names_permission"] = [
                c for c in self.bot.settings.get("names_permission", [])
                if c != chat_id]
            self.bot.settings["webapp_permission"] = [
                c for c in self.bot.settings.get("webapp_permission", [])
                if c != chat_id]
            self.bot.settings["webapp_revoked"] = [
                c for c in self.bot.settings.get("webapp_revoked", [])
                if c != chat_id]
            self.bot.settings.get("names", {}).pop(str(chat_id), None)
            self.bot.save_settings()
            self.data.log("إلغاء ربط مشرف %s" % label)
            win.destroy()
            self._supervisors_window()

        def edit_name():
            selection = box.curselection()
            if not selection or not supervisors:
                messagebox.showwarning("المشرفون", "اختر مشرفاً من القائمة.")
                return
            chat_id = supervisors[selection[0]]
            old = names.get(str(chat_id)) or ""
            dialog = tk.Toplevel(win)
            dialog.title("تحرير اسم المشرف")
            dialog.geometry("360x170")
            tk.Label(dialog, text="اسم المشرف:",
                     font=("Segoe UI", 12, "bold")).pack(pady=10)
            entry = tk.Entry(dialog, font=("Segoe UI", 13), width=28)
            entry.insert(0, old)
            entry.pack(pady=4)
            entry.focus_set()

            def save_name():
                new = entry.get().strip()
                if not new:
                    return
                self.bot.settings.setdefault("names", {})[str(chat_id)] = new
                self.bot.save_settings()
                self.data.log("تحرير اسم مشرف: %s ← %s" % (old, new))
                dialog.destroy()
                win.destroy()
                self._supervisors_window()
                self.refresh_grid()

            tk.Button(dialog, text="حفظ الاسم", command=save_name,
                      font=("Segoe UI", 12, "bold")).pack(pady=10)

        def toggle_bulk():
            selection = box.curselection()
            if not selection or not supervisors:
                messagebox.showwarning("المشرفون", "اختر مشرفاً من القائمة.")
                return
            chat_id = supervisors[selection[0]]
            label = names.get(str(chat_id)) or chat_id
            granted = self.bot.settings.setdefault("bulk_permission", [])
            if chat_id in granted:
                granted.remove(chat_id)
                action = "سحب"
            else:
                granted.append(chat_id)
                action = "منح"
            self.bot.save_settings()
            self.data.log("%s صلاحية التحضير الكامل للمشرف %s"
                          % (action, label))
            self.bot.push_buttons_silent()
            win.destroy()
            self._supervisors_window()

        def toggle_names():
            selection = box.curselection()
            if not selection or not supervisors:
                messagebox.showwarning("المشرفون", "اختر مشرفاً من القائمة.")
                return
            chat_id = supervisors[selection[0]]
            if self.bot.is_manager(chat_id):
                messagebox.showwarning(
                    "المشرفون", "المدير له صلاحية التحضير بالأسماء دائماً.")
                return
            label = names.get(str(chat_id)) or chat_id
            granted = self.bot.settings.setdefault("names_permission", [])
            if chat_id in granted:
                granted.remove(chat_id)
                action = "سحب"
            else:
                granted.append(chat_id)
                action = "منح"
            self.bot.save_settings()
            self.data.log("%s صلاحية التحضير بالأسماء للمشرف %s"
                          % (action, label))
            self.bot.push_buttons_silent()
            win.destroy()
            self._supervisors_window()

        actions = tk.Frame(win)
        actions.pack(pady=6)
        tk.Button(actions, text="منح/سحب صلاحية التحضير الكامل",
                  command=toggle_bulk,
                  font=("Segoe UI", 12, "bold")).pack(side="right", padx=6)
        tk.Button(actions, text="منح/سحب صلاحية التحضير بالأسماء",
                  command=toggle_names,
                  font=("Segoe UI", 12, "bold")).pack(side="right", padx=6)
        def toggle_webapp():
            selection = box.curselection()
            if not selection or not supervisors:
                messagebox.showwarning("المشرفون", "اختر مشرفاً من القائمة.")
                return
            chat_id = supervisors[selection[0]]
            if self.bot.is_manager(chat_id):
                messagebox.showwarning(
                    "المشرفون", "المدير له صلاحية صفحة الحضور دائماً.")
                return
            label = names.get(str(chat_id)) or chat_id
            if self.bot.has_webapp(chat_id):
                self.bot.revoke_webapp(chat_id)
                action = "سحب"
            else:
                self.bot.grant_webapp(chat_id)
                action = "منح"
            self.bot.save_settings()
            self.data.log("%s صلاحية صفحة الحضور للمشرف %s"
                          % (action, label))
            self.bot.push_buttons_silent()
            win.destroy()
            self._supervisors_window()

        tk.Button(actions, text="منح/سحب صلاحية صفحة الحضور",
                  command=toggle_webapp,
                  font=("Segoe UI", 12, "bold")).pack(side="right", padx=6)
        tk.Button(actions, text="✏️ تحرير الاسم", command=edit_name,
                  font=("Segoe UI", 12, "bold")).pack(side="right", padx=6)
        tk.Button(actions, text="إلغاء ربط المختار",
                  command=remove_selected,
                  font=("Segoe UI", 12)).pack(side="right", padx=6)
        pending = self.bot.settings.get("pending_supervisors", [])
        tk.Label(win, text="طلبات مشرفين بانتظار موافقتك: %d"
                 % len(pending),
                 font=("Segoe UI", 12, "bold")).pack(pady=(10, 2))
        box0 = tk.Listbox(win, font=("Segoe UI", 12), width=64, height=5)
        box0.pack(padx=12, pady=4, fill="both")
        for request in pending:
            box0.insert("end", "%s — طلب الربط %s"
                        % (request.get("name", "مشرف"),
                           request.get("date", "")))
        if not pending:
            box0.insert("end", "لا توجد طلبات بانتظار الموافقة.")
        row = tk.Frame(win)
        row.pack(pady=6)

        def decide(approve):
            selection = box0.curselection()
            if not selection or not pending:
                messagebox.showwarning("المشرفون", "اختر طلباً من القائمة.")
                return
            request = pending.pop(selection[0])
            chat_id = request.get("chat_id")
            self.bot.settings["pending_supervisors"] = pending
            if approve:
                self.bot.settings.setdefault(
                    "supervisors", []).append(chat_id)
                self.bot.settings.setdefault(
                    "names", {})[str(chat_id)] = request.get("name", "مشرف")
                self.bot.grant_webapp(chat_id)
                self.bot.save_settings()
                self.bot.send(
                    chat_id,
                    "وافق المدير على ربطك مشرفاً على كشف الأجانب "
                    "(الإصدار الثاني).\nأرسل رقم العامل فقط للتحضير، "
                    "أو اضغط زراً:", buttons=self.bot.main_buttons(chat_id))
                self.data.log("موافقة المدير على مشرف %s"
                              % request.get("name", "مشرف"))
                self.bot.push_buttons_silent(exclude=chat_id)
            else:
                self.bot.save_settings()
                self.bot.send(chat_id, "رفض المدير طلب ربطك مشرفاً.")
                self.data.log("رفض المدير مشرف %s"
                              % request.get("name", "مشرف"))
            win.destroy()
            self._supervisors_window()

        tk.Button(row, text="✅ موافقة", font=("Segoe UI", 12, "bold"),
                  command=lambda: decide(True)).pack(side="right", padx=6)
        tk.Button(row, text="❌ رفض", font=("Segoe UI", 12, "bold"),
                  command=lambda: decide(False)).pack(side="right", padx=6)
        tk.Label(win, text="آخر ما اعتمده المشرفون:",
                 font=("Segoe UI", 12, "bold")).pack(pady=(8, 2))
        approved = [e for e in self.data.log_list()
                    if str(e.get("source", "")).startswith("البوت")]
        box2 = tk.Listbox(win, font=("Segoe UI", 11), width=64, height=10)
        box2.pack(padx=12, pady=4, fill="both", expand=True)
        for entry in reversed(approved[-50:]):
            box2.insert("end", "%s — %s — %s"
                        % (entry.get("time", ""), entry.get("source", ""),
                           entry.get("action", "")))
        if not approved:
            box2.insert("end", "لا يوجد اعتماد من المشرفين بعد.")
        tk.Button(win, text="إلغاء ربط المشرف المختار",
                  font=("Segoe UI", 12, "bold"),
                  command=remove_selected).pack(pady=12)

    def _bot_settings(self):
        win = self._single_window("bot")
        if win is None:
            return
        win.title("بوت الإصدار الثاني — الأجانب")
        win.geometry("520x560")
        tk.Label(win, text="توكن البوت الجديد (من BotFather):",
                 font=("Segoe UI", 12)).pack(anchor="e", padx=12, pady=(14, 2))
        token_var = tk.StringVar(value=self.bot.settings.get("token", ""))
        tk.Entry(win, textvariable=token_var, show="•", width=58
                 ).pack(padx=12)
        tk.Label(win, text="كود المشرفين (يرسله المشرف للبوت للربط):",
                 font=("Segoe UI", 12)).pack(anchor="e", padx=12, pady=(14, 2))
        code_var = tk.StringVar(value=self.bot.settings.get("code", ""))
        tk.Entry(win, textvariable=code_var, width=30).pack(padx=12)
        tk.Label(win, text="رقم المدير في تلقرام (chat id) — يدير المشرفين "
                           "من البوت نفسه:",
                 font=("Segoe UI", 12)).pack(anchor="e", padx=12,
                                             pady=(14, 2))
        manager_var = tk.StringVar(
            value=str(self.bot.settings.get("manager_id") or ""))
        tk.Entry(win, textvariable=manager_var, width=30).pack(padx=12)
        tk.Label(win, text="رقمك يظهر بجانب اسمك في خانة المشرفين بعد "
                           "ربطك مشرفاً. يُحفظ في هذا الكمبيوتر فقط.",
                 font=("Segoe UI", 10)).pack(pady=(2, 0))
        tk.Label(win, text="كود ربط صفحة الحضور (مرة واحدة عند "
                           "تجهيزها، ثم يفرغ وحده):",
                 font=("Segoe UI", 12)).pack(anchor="e", padx=12,
                                             pady=(14, 2))
        pair_var = tk.StringVar(
            value=self.bot.settings.get("webapp_pair_code", ""))
        tk.Entry(win, textvariable=pair_var, width=30).pack(padx=12)
        tk.Label(win, text="حالة صفحة الحضور: %s" % (
            "مربوطة بالبرنامج ✓"
            if self.bot.settings.get("webapp_secret")
            else "غير مربوطة بعد"),
            font=("Segoe UI", 10)).pack(pady=(2, 0))
        count = len(self.bot.settings.get("supervisors", []))
        tk.Label(win, text="المشرفون المربوطون الآن: %d" % count,
                 font=("Segoe UI", 12)).pack(pady=10)

        def save_and_start():
            self.bot.settings["webapp_pair_code"] = \
                pair_var.get().strip()
            self.bot.settings["token"] = token_var.get().strip()
            self.bot.settings["code"] = code_var.get().strip()
            manager_text = manager_var.get().strip().translate(
                str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
                              "01234567890123456789"))
            self.bot.settings["manager_id"] = (
                int(manager_text) if manager_text.isdigit() else "")
            self.bot.save_settings()
            if self.bot.settings["manager_id"]:
                threading.Thread(
                    target=self.bot._push_one_silent,
                    args=(self.bot.settings["manager_id"],),
                    daemon=True).start()
            if self.bot.settings["token"]:
                try:
                    me = self.bot.api("getMe", timeout=5)
                    username = me.get("result", {}).get("username", "")
                except Exception as exc:
                    messagebox.showerror(
                        "البوت", "لم يتصل البوت، تأكد من التوكن.\n%s" % exc)
                    return
                self.bot.start()
                self.bot_status.set("البوت يعمل: @%s" % username)
                messagebox.showinfo(
                    "البوت", "البوت يعمل: @%s\nالمشرف يفتحه ويرسل الكود للربط."
                    % username)
            win.destroy()

        def unlink_all():
            self.bot.settings["supervisors"] = []
            self.bot.settings["names"] = {}
            self.bot.save_settings()
            messagebox.showinfo("البوت", "فُصل كل المشرفين.")
            win.destroy()

        tk.Button(win, text="حفظ وتشغيل البوت", font=("Segoe UI", 12, "bold"),
                  command=save_and_start).pack(pady=8)
        tk.Button(win, text="فصل كل المشرفين", command=unlink_all).pack()

    def _bot_changed(self):
        # تجميع تحديثات الشبكة: إعادة رسم واحدة لا لكل رسالة
        if getattr(self, "_refresh_pending", False):
            return
        self._refresh_pending = True

        def _do():
            self._refresh_pending = False
            self.refresh_grid()
        self.after_idle(_do)

    def _drain_bot_queue(self):
        # خطأ في رسالة لا يوقف تصريف الطابور أبداً، وعدد محدود
        # في كل دورة حتى تتنفس الواجهة بين الرسائل. offset يتقدم
        # بعد معالجة كل رسالة فقط، لا قبلها.
        try:
            for _ in range(20):
                try:
                    item = self.bot.queue.get_nowait()
                except queue.Empty:
                    break
                update_id = None
                try:
                    _uid = None
                    if item and item[0] in ("photo",):
                        _uid = item[5] if len(item) > 5 else None
                    elif item and item[0] == "webapp":
                        result = self.bot.apply_webapp_op(item[1])
                        with self.bot._webapp_lock:
                            self.bot._webapp_results.append(result)
                    elif item and item[0] == "cb":
                        _uid = item[6] if len(item) > 6 else None
                    elif item and item[0] not in ("ack", "photo_done"):
                        _uid = item[5] if len(item) > 5 else None
                    if _uid and not self.bot.claim_processing(_uid):
                        continue  # مكرر وصل الطابور مرتين: يُهمل
                    if item and item[0] == "ack":
                        self.bot.ack_offset(item[1])
                    elif item and item[0] == "photo":
                        update_id = item[5] if len(item) > 5 else None
                        threading.Thread(
                            target=self.bot.handle_photo,
                            args=(item[1], item[2], item[3],
                                  item[4] if len(item) > 4 else None,
                                  update_id),
                            daemon=True).start()
                        update_id = None  # يُؤكد بعد photo_done
                    elif item and item[0] == "photo_done":
                        update_id = item[5] if len(item) > 5 else None
                        self.bot.photo_done(
                            item[1], item[2], item[3],
                            item[4] if len(item) > 4 else None)
                    elif item and item[0] == "cb":
                        update_id = item[6] if len(item) > 6 else None
                        self.bot.handle_callback(
                            item[1], item[2], item[3],
                            item[4] if len(item) > 4 else None,
                            item[5] if len(item) > 5 else "")
                    else:
                        chat_id, text, name = item[:3]
                        update_id = item[5] if len(item) > 5 else None
                        self.bot.handle(
                            chat_id, text, name,
                            time_text=item[3] if len(item) > 3 else "",
                            msg_date=item[4] if len(item) > 4 else None)
                except Exception as exc:
                    try:
                        import traceback
                        with open(os.path.join(
                                script_dir(), "kashf2_error.log"), "a",
                                encoding="utf-8") as f:
                            f.write("\n--- %s ---\n"
                                    % datetime.datetime.now().isoformat())
                            traceback.print_exc(file=f)
                    except Exception:
                        pass
                    try:
                        if self.data._batch_depth:
                            self.data._batch_depth = 1
                            self.data.end_batch()
                    except Exception:
                        self.data._batch_depth = 0
                    try:
                        chat_id = (item[1] if item and item[0] in
                                   ("photo", "photo_done", "cb")
                                   else item[0])
                        # حالة المحادثة تُصفّى مع رد الخطأ، فلا تعلق
                        # الخطوة القديمة وتخطف ضغطة القائمة التالية
                        self.bot.states.pop(chat_id, None)
                        if isinstance(exc, SaveError):
                            text = ("⚠️ لم يُحفظ طلبك، أعد الإرسال. "
                                    "لم يُسجل شيء.")
                        else:
                            text = ("⚠️ حدث خطأ أثناء تنفيذ طلبك ولم "
                                    "يكتمل. أعد إرساله، وإن تكرر "
                                    "أخبر المدير.")
                        self.bot.send(
                            chat_id, text,
                            buttons=self.bot.main_buttons(chat_id))
                    except Exception:
                        pass
                finally:
                    if update_id:
                        self.bot.ack_offset(update_id)
        except Exception:
            pass
        pdf_queue = getattr(self, "_pdf_queue", None)
        if pdf_queue is not None:
            try:
                while True:
                    kind, payload = pdf_queue.get_nowait()
                    if kind == "done":
                        payload()
                    else:
                        self.bot_status.set("تعذر تجهيز PDF")
                        messagebox.showerror(
                            "PDF", "لم يُجهز ملف PDF.\n%s" % payload)
            except queue.Empty:
                pass
            except Exception:
                pass
        # مزامنة صفحة الحضور كل ثانية تقريباً من الخيط الرئيسي
        tick = getattr(self, "_webapp_tick_at", 0)
        if time.time() - tick >= 1:
            self._webapp_tick_at = time.time()
            try:
                self.bot.webapp_tick()
            except Exception:
                pass
        self.after(300, self._drain_bot_queue)


def main():
    try:
        App().mainloop()
    except Exception:
        try:
            import traceback
            with open(os.path.join(script_dir(), "kashf2_error.log"), "a",
                      encoding="utf-8") as f:
                f.write("\n--- %s ---\n" % datetime.datetime.now().isoformat())
                traceback.print_exc(file=f)
        except Exception:
            pass
        raise


if __name__ == "__main__":
    main()
