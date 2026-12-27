import streamlit as st
import requests
import edge_tts
import asyncio
import re
from io import BytesIO
from PIL import Image, ImageDraw

if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.LANCZOS

from moviepy.editor import ImageClip, VideoFileClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - Realistic Studio", page_icon="🎬", layout="centered")
st.title("🎬 Liton AI - রিয়েলিস্টিক ও ক্যারেক্টার ভয়েস ভিডিও মেকার")

WIKI_API = "https://" + "commons." + "wikimedia.org/w/api.php"
WP_EN_API = "https://" + "en." + "wikipedia.org/w/api.php"
WP_BN_API = "https://" + "bn." + "wikipedia.org/w/api.php"
OPENVERSE_API = "https://" + "api." + "openverse.org/v1/images/"
HEADERS = {"User-Agent": "LitonAIRealisticStudio/2.0 (https://streamlit.io)"}

# ১. প্রম্পট থেকে গল্প/তথ্যভিত্তিক স্ক্রিপ্ট এবং ইংরেজি ভিজ্যুয়াল কীওয়ার্ড বের করা
def build_realistic_script(prompt):
    is_bengali = bool(re.search(r"[\u0980-\u09FF]", prompt))
    api_url = WP_BN_API if is_bengali else WP_EN_API
    english_keyword = prompt

    try:
        r = requests.get(api_url, params={"action": "query", "list": "search", "srsearch": prompt, "format": "json", "srlimit": 1}, headers=HEADERS, timeout=15).json()
        search_res = r.get("query", {}).get("search", [])
        if search_res:
            title = search_res[0]["title"]
            if is_bengali:
                ll_r = requests.get(WP_BN_API, params={"action": "query", "prop": "langlinks", "lllang": "en", "titles": title, "format": "json"}, headers=HEADERS, timeout=15).json()
                for _, p in ll_r.get("query", {}).get("pages", {}).items():
                    if "langlinks" in p:
                        english_keyword = p["langlinks"][0]["*"]

            ext_r = requests.get(api_url, params={"action": "query", "prop": "extracts", "exintro": True, "explaintext": True, "titles": title, "format": "json"}, headers=HEADERS, timeout=15).json()
            for _, p in ext_r.get("query", {}).get("pages", {}).items():
                text = p.get("extract", "")
                if text:
                    delimiter = "।" if is_bengali else "."
                    sentences = [s.strip() + delimiter for s in text.split(delimiter) if len(s.strip()) > 20]
                    if len(sentences) >= 3:
                        return sentences[:3], english_keyword, is_bengali
    except Exception:
        pass

    # যদি উইকিপিডিয়ায় সরাসরি না মেলে, তবে প্রাকৃতিক কথোপকথন ও ডকুমেন্টারি ধাঁচের স্ক্রিপ্ট তৈরি করবে
    if is_bengali:
        script = [
            f"আপনি কি কখনো ভেবে দেখেছেন, {prompt} আমাদের চারপাশের জগৎকে কীভাবে প্রভাবিত করে?",
            f"গভীরভাবে লক্ষ্য করলে দেখা যায়, {prompt}-এর পেছনে লুকিয়ে আছে দারুণ সব বাস্তব গল্প ও রহস্য।",
            f"তাই আজকের এই দৃশ্যগুলো আমাদের নতুন করে ভাবতে এবং বাস্তবতাকে কাছ থেকে দেখতে শেখায়।"
        ]
    else:
        script = [
            f"Have you ever wondered how {prompt} shapes the world around us?",
            f"When we look closer, {prompt} reveals fascinating stories and hidden realities.",
            f"These moments invite us to see the true beauty and depth of {prompt}."
        ]
    return script, english_keyword, is_bengali

# ২. আসল ভিডিও ফুটেজ ও একাধিক রিয়েল ফটোগ্রাফ সংগ্রহ (নীল ব্যাকগ্রাউন্ড এড়াতে ডাবল সোর্স)
def get_real_visual_clip(search_keyword, duration, scene_num):
    # মূল শব্দগুলো আলাদা করে নেওয়া যাতে সার্চ কখনো ব্যর্থ না হয়
    clean_kw = re.sub(r"[^\w\s]", "", search_keyword).strip()
    if not clean_kw:
        clean_kw = "nature landscape"

    # ধাপ ক: Wikimedia Commons থেকে আসল চলমান ভিডিও ফাইল আনা
    try:
        params = {
            "action": "query", "generator": "search",
            "gsrsearch": f"filetype:video {clean_kw}",
            "gsrnamespace": 6, "gsrlimit": 6,
            "prop": "imageinfo", "iiprop": "url|size", "format": "json"
        }
        res = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=20).json()
        pages = list(res.get("query", {}).get("pages", {}).values())
        if pages:
            selected = pages[scene_num % len(pages)]
            info = selected.get("imageinfo", [{}])[0]
            vid_url = info.get("url", "")
            if vid_url and info.get("size", 0) < 18_000_000 and (vid_url.endswith(".webm") or vid_url.endswith(".mp4")):
                v_r = requests.get(vid_url, headers=HEADERS, timeout=30)
                if v_r.status_code == 200:
                    raw_path = f"real_vid_{scene_num}.webm"
                    with open(raw_path, "wb") as f:
                        f.write(v_r.content)
                    clip = VideoFileClip(raw_path).without_audio()
                    clip = clip.loop(duration=duration) if clip.duration < duration else clip.subclip(0, duration)
                    return clip.resize((854, 480))
    except Exception:
        pass

    # ধাপ খ: Wikimedia এবং Openverse থেকে প্রতিটি সিনের জন্য আলাদা আসল ফটোগ্রাফ আনা
    img_path = f"real_photo_{scene_num}.jpg"
    got_photo = False

    # সোর্স ১: Wikimedia Photos
    try:
        params_img = {
            "action": "query", "generator": "search",
            "gsrsearch": f"filetype:bitmap {clean_kw}",
            "gsrnamespace": 6, "gsrlimit": 8,
            "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 854, "format": "json"
        }
        res_i = requests.get(WIKI_API, params=params_img, headers=HEADERS, timeout=20).json()
        valid_urls = []
        for _, p_data in res_i.get("query", {}).get("pages", {}).items():
            t_url = p_data.get("imageinfo", [{}])[0].get("thumburl", "")
            if t_url and not t_url.lower().endswith(".svg"):
                valid_urls.append(t_url)
        if valid_urls:
            chosen_url = valid_urls[scene_num % len(valid_urls)]
            img_r = requests.get(chosen_url, headers=HEADERS, timeout=15)
            if img_r.status_code == 200:
                Image.open(BytesIO(img_r.content)).convert("RGB").resize((854, 480)).save(img_path)
                got_photo = True
    except Exception:
        pass

    # সোর্স ২: Openverse Free HD Photography (যদি Wikimedia-তে না পাওয়া যায়)
    if not got_photo:
        try:
            ov_res = requests.get(OPENVERSE_API, params={"q": clean_kw, "page_size": 6}, headers=HEADERS, timeout=15).json()
            results = ov_res.get("results", [])
            if results:
                chosen = results[scene_num % len(results)]
                img_url = chosen.get("url") or chosen.get("thumbnail")
                if img_url:
                    img_r = requests.get(img_url, headers=HEADERS, timeout=15)
                    if img_r.status_code == 200:
                        Image.open(BytesIO(img_r.content)).convert("RGB").resize((854, 480)).save(img_path)
                        got_photo = True
        except Exception:
            pass

    # সোর্স ৩: সাধারণ দৃশ্যের ব্যাকআপ ফটোগ্রাফ (যাতে কখনোই নীল কার্ড না আসে)
    if not got_photo:
        try:
            ov_fallback = requests.get(OPENVERSE_API, params={"q": "cinematic nature", "page_size": 4}, headers=HEADERS, timeout=15).json()
            fb_res = ov_fallback.get("results", [])
            if fb_res:
                fb_url = fb_res[scene_num % len(fb_res)].get("thumbnail")
                img_r = requests.get(fb_url, headers=HEADERS, timeout=15)
                if img_r.status_code == 200:
                    Image.open(BytesIO(img_r.content)).convert("RGB").resize((854, 480)).save(img_path)
                    got_photo = True
        except Exception:
            pass

    if not got_photo:
        img = Image.new("RGB", (854, 480), color=(20, 20, 20))
        img.save(img_path)

    # সিনেম্যাটিক ধীরগতির ক্যামেরা জুম মোশন
    base_clip = ImageClip(img_path).set_duration(duration)
    return base_clip.resize(lambda t: 1 + 0.045 * t)

# ৩. ক্যারেক্টার-ভিত্তিক মাল্টিপল ভয়েস (প্রতিটি সিনে আলাদা চরিত্র ও আবেগপূর্ণ টোন)
async def generate_character_voice(text, is_bengali, scene_num, output_file):
    if is_bengali:
        # ৩টি আলাদা চরিত্র: নারী উপস্থাপক, পুরুষ বিশ্লেষক, এবং গভীর ন্যারেটর
        characters = [
            {"voice": "bn-BD-NabanitaNeural", "rate": "+2%", "pitch": "+2Hz"},
            {"voice": "bn-BD-PradeepNeural", "rate": "-2%", "pitch": "+0Hz"},
            {"voice": "bn-BD-NabanitaNeural", "rate": "-5%", "pitch": "-3Hz"}
        ]
    else:
        # ইংরেজিতে ৩টি আলাদা চরিত্র: Jenny (নারী), Guy (পুরুষ), Christopher (গভীর ন্যারেটর)
        characters = [
            {"voice": "en-US-JennyNeural", "rate": "+0%", "pitch": "+1Hz"},
            {"voice": "en-US-GuyNeural", "rate": "-2%", "pitch": "-1Hz"},
            {"voice": "en-US-ChristopherNeural", "rate": "-5%", "pitch": "-4Hz"}
        ]
    char = characters[scene_num % len(characters)]
    communicate = edge_tts.Communicate(text, char["voice"], rate=char["rate"], pitch=char["pitch"])
    await communicate.save(output_file)

# শুধুমাত্র ১টি প্রম্পট বক্স এবং ১টি বাটন
prompt = st.text_area("আপনার ভিডিওর প্রম্পট লিখুন (বাংলা বা ইংরেজি)", placeholder="যেমন: বাঘ, সুন্দরবন, মহাকাশ, অথবা Waterfall in forest", height=110)

if st.button("🚀 রিয়েলিস্টিক ভিডিও তৈরি করুন", use_container_width=True):
    if not prompt.strip():
        st.error("দয়া করে প্রম্পট বক্সে কিছু লিখুন!")
    else:
        try:
            with st.spinner("ক্যারেক্টার ভয়েস ও রিয়েলিস্টিক দৃশ্য দিয়ে ভিডিও তৈরি হচ্ছে..."):
                sentences, eng_kw, is_bn = build_realistic_script(prompt.strip())
                clips = []
                for i, sentence in enumerate(sentences):
                    audio_path = f"char_v_{i}.mp3"
                    asyncio.run(generate_character_voice(sentence, is_bn, i, audio_path))
                    a_clip = AudioFileClip(audio_path)

                    v_clip = get_real_visual_clip(eng_kw, a_clip.duration, i).set_audio(a_clip)
                    clips.append(v_clip)

                final_video = concatenate_videoclips(clips, method="compose")
                out_file = "liton_realistic_story.mp4"
                final_video.write_videofile(out_file, fps=20, codec="libx264", audio_codec="aac", preset="ultrafast", logger=None)

            st.success("আপনার রিয়েলিস্টিক ক্যারেক্টার-ভয়েস ভিডিও তৈরি সম্পন্ন!")
            st.video(out_file)
            with open(out_file, "rb") as f:
                st.download_button("📥 ভিডিও ডাউনলোড করুন", f, file_name="liton_realistic_video.mp4", use_container_width=True)
        except Exception as e:
            st.error(f"সমস্যা হয়েছে: {e}")
