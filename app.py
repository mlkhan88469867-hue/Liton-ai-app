import streamlit as st
import requests
import edge_tts
import asyncio
import textwrap
from io import BytesIO
from PIL import Image, ImageDraw
from moviepy.editor import ImageClip, VideoFileClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - No-Key Cinematic Video", page_icon="🎬", layout="wide")
st.title("🎬 Liton AI - কোনো API Key ছাড়াই সিনেম্যাটিক ও রিয়েলিস্টিক ভিডিও মেকার")

WIKI_API = "https://" + "commons." + "wikimedia.org/w/api.php"
WP_EN_API = "https://" + "en." + "wikipedia.org/w/api.php"
WP_BN_API = "https://" + "bn." + "wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "LitonAINoKeyVideoMaker/1.0 (https://streamlit.io)"}

# ১. কোনো API Key ছাড়াই বিষয় অনুযায়ী তথ্য ও স্ক্রিপ্ট তৈরি
def get_free_script(topic, is_bengali):
    api_url = WP_BN_API if is_bengali else WP_EN_API
    try:
        params = {
            "action": "query",
            "list": "search",
            "srsearch": topic,
            "format": "json",
            "srlimit": 1
        }
        r = requests.get(api_url, params=params, headers=HEADERS, timeout=15).json()
        search_res = r.get("query", {}).get("search", [])
        if search_res:
            title = search_res[0]["title"]
            ext_params = {
                "action": "query",
                "prop": "extracts",
                "exintro": True,
                "explaintext": True,
                "titles": title,
                "format": "json"
            }
            ext_r = requests.get(api_url, params=ext_params, headers=HEADERS, timeout=15).json()
            pages = ext_r.get("query", {}).get("pages", {})
            for _, p in pages.items():
                text = p.get("extract", "")
                if text:
                    delimiter = "।" if is_bengali else "."
                    raw_sentences = [s.strip() + delimiter for s in text.split(delimiter) if len(s.strip()) > 15]
                    if len(raw_sentences) >= 2:
                        return raw_sentences[:3]
    except Exception:
        pass

    # ব্যাকআপ স্ক্রিপ্ট (যদি উইকিপিডিয়ায় সরাসরি না পাওয়া যায়)
    if is_bengali:
        return [
            f"আজ আমরা জানব {topic} সম্পর্কে কিছু অজানা ও চমৎকার তথ্য।",
            f"বর্তমান সময়ে {topic} নিয়ে মানুষের আগ্রহ দিন দিন বেড়েই চলেছে।",
            f"সঠিক জ্ঞান ও ধারণার মাধ্যমে আমরা {topic} বিষয়টি আরও গভীরভাবে বুঝতে পারি।"
        ]
    else:
        return [
            f"Today we explore fascinating facts about {topic}.",
            f"Around the world, {topic} continues to inspire curiosity and discovery.",
            f"Understanding {topic} opens up a whole new perspective on our world."
        ]

# ২. কোনো API Key ছাড়াই আসল চলমান ভিডিও ফুটেজ বা সিনেম্যাটিক মোশন ক্লিপ তৈরি
def get_nokey_cinematic_clip(search_keyword, duration, scene_num):
    # ধাপ ক: Wikimedia Commons থেকে আসল চলমান ভিডিও ফাইল খোঁজা (কোনো Key ছাড়াই)
    try:
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:video {search_keyword}",
            "gsrnamespace": 6,
            "gsrlimit": 5,
            "prop": "imageinfo",
            "iiprop": "url|size",
            "format": "json"
        }
        res = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=20).json()
        pages = res.get("query", {}).get("pages", {})
        for _, p_data in pages.items():
            info = p_data.get("imageinfo", [{}])[0]
            vid_url = info.get("url", "")
            size_bytes = info.get("size", 0)
            # দ্রুত ডাউনলোডের জন্য ১৫ মেগাবাইটের নিচের আসল ভিডিও নেওয়া হবে
            if vid_url and size_bytes < 15_000_000 and (vid_url.endswith(".webm") or vid_url.endswith(".mp4")):
                v_r = requests.get(vid_url, headers=HEADERS, timeout=30)
                if v_r.status_code == 200:
                    raw_path = f"nokey_vid_{scene_num}.webm"
                    with open(raw_path, "wb") as f:
                        f.write(v_r.content)
                    clip = VideoFileClip(raw_path).without_audio()
                    if clip.duration < duration:
                        clip = clip.loop(duration=duration)
                    else:
                        clip = clip.subclip(0, duration)
                    return clip.resize((854, 480)), "Real Moving Video (No-Key)"
    except Exception:
        pass

    # ধাপ খ: ভিডিও ফাইল না পাওয়া গেলে আসল ফটোগ্রাফ ডাউনলোড করে সিনেম্যাটিক জুম মোশন দেওয়া
    img_path = f"nokey_img_{scene_num}.jpg"
    got_img = False
    try:
        params_img = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {search_keyword}",
            "gsrnamespace": 6,
            "gsrlimit": 5,
            "prop": "imageinfo",
            "iiprop": "url",
            "iiurlwidth": 854,
            "format": "json"
        }
        res_i = requests.get(WIKI_API, params=params_img, headers=HEADERS, timeout=20).json()
        pages_i = res_i.get("query", {}).get("pages", {})
        idx = 0
        for _, p_data in pages_i.items():
            t_url = p_data.get("imageinfo", [{}])[0].get("thumburl", "")
            if t_url and not t_url.lower().endswith(".svg"):
                if idx == scene_num or not got_img:
                    img_r = requests.get(t_url, headers=HEADERS, timeout=15)
                    if img_r.status_code == 200:
                        Image.open(BytesIO(img_r.content)).convert("RGB").resize((854, 480)).save(img_path)
                        got_img = True
                        if idx == scene_num:
                            break
                idx += 1
    except Exception:
        pass

    if not got_img:
        colors = [(15, 23, 42), (30, 58, 138), (17, 94, 89)]
        img = Image.new("RGB", (854, 480), color=colors[scene_num % 3])
        draw = ImageDraw.Draw(img)
        draw.rectangle([25, 25, 829, 455], outline=(255, 255, 255), width=3)
        draw.text((280, 220), textwrap.fill(search_keyword.upper(), width=25), fill=(255, 255, 255))
        img.save(img_path)

    base_clip = ImageClip(img_path).set_duration(duration)
    moving_clip = base_clip.resize(lambda t: 1 + 0.05 * t)
    return moving_clip, "Cinematic Motion Visual"

async def generate_audio(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

tab1, tab2 = st.tabs(["🎬 Key ছাড়াই সিনেম্যাটিক ভিডিও", "🎙️ ফ্রি ভয়েস জেনারেটর"])

with tab1:
    st.subheader("কোনো API Key ছাড়াই আসল ভিডিও ফুটেজ ও ভয়েস দিয়ে ভিডিও তৈরি করুন")
    topic = st.text_input("ভিডিওর বিষয় লিখুন (বাংলা বা ইংরেজি)", placeholder="যেমন: মহাকাশ ও চাঁদ, বা বাঘ, বা পদ্মা সেতু")
    english_visual_hint = st.text_input("ভিজ্যুয়ালের জন্য ২ শব্দের ইংরেজি কীওয়ার্ড দিন (আসল ভিডিও খুঁজতে)", placeholder="যেমন: space rocket, tiger forest, ocean waves")
    v_lang = st.selectbox("ভয়েস ভাষা বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])

    if st.button("🚀 ভিডিও তৈরি করুন (কোনো Key লাগবে না)", key="btn_nokey_vid"):
        if not topic:
            st.error("দয়া করে ভিডিওর বিষয় লিখুন!")
        else:
            try:
                is_bn = "bn-BD" in v_lang
                search_kw = english_visual_hint.strip() if english_visual_hint.strip() else topic

                with st.spinner("১/৩: বিষয় অনুযায়ী স্ক্রিপ্ট তৈরি হচ্ছে..."):
                    sentences = get_free_script(topic, is_bn)
                    st.info("**তৈরি হওয়া স্ক্রিপ্ট:**\n\n" + "\n\n".join(sentences))

                with st.spinner("২/৩: আসল চলমান ভিডিও ফুটেজ ও ভয়েস যুক্ত হচ্ছে..."):
                    voice_code = v_lang.split(" ")[0]
                    clips = []
                    for i, sentence in enumerate(sentences):
                        audio_path = f"nk_voice_{i}.mp3"
                        asyncio.run(generate_audio(sentence, voice_code, audio_path))
                        a_clip = AudioFileClip(audio_path)

                        v_clip, source_used = get_nokey_cinematic_clip(search_kw, a_clip.duration, i)
                        v_clip = v_clip.set_audio(a_clip)
                        clips.append(v_clip)
                        st.write(f"✅ **সিন {i+1} ({source_used}):** {sentence}")

                with st.spinner("৩/৩: ফাইনাল সিনেম্যাটিক ভিডিও রেন্ডার হচ্ছে..."):
                    final_video = concatenate_videoclips(clips, method="compose")
                    out_file = "liton_nokey_cinematic.mp4"
                    final_video.write_videofile(out_file, fps=20, codec="libx264", audio_codec="aac", preset="ultrafast", logger=None)
                    
                    st.success("কোনো API Key ছাড়াই আপনার সিনেম্যাটিক ভিডিও তৈরি সম্পন্ন!")
                    st.video(out_file)
                    with open(out_file, "rb") as f:
                        st.download_button("📥 ভিডিও ডাউনলোড করুন", f, file_name="liton_cinematic_video.mp4")
            except Exception as e:
                st.error(f"সমস্যা হয়েছে: {e}")

with tab2:
    st.subheader("যেকোনো লেখা থেকে মানুষের কণ্ঠে অডিও তৈরি")
    tts_text = st.text_area("যে লেখাটি অডিও করতে চান তা লিখুন", height=110)
    tts_voice = st.selectbox("কণ্ঠ বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"], key="tts_nk")
    if st.button("ভয়েস তৈরি করুন", key="btn_nk_tts"):
        if not tts_text:
            st.error("দয়া করে কিছু লিখুন!")
        else:
            try:
                with st.spinner("অডিও তৈরি হচ্ছে..."):
                    asyncio.run(generate_audio(tts_text, tts_voice.split(" ")[0], "speech.mp3"))
                    st.audio("speech.mp3")
                    with open("speech.mp3", "rb") as f:
                        st.download_button("অডিও ডাউনলোড করুন", f, file_name="liton_ai_voice.mp3")
            except Exception as e:
                st.error(f"সমস্যা হয়েছে: {e}")
