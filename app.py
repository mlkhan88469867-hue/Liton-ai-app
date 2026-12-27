import streamlit as st
import requests
import edge_tts
import asyncio
import re
from io import BytesIO
from PIL import Image

if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.LANCZOS

from moviepy.editor import ImageClip, VideoFileClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - Studio & Agent", page_icon="🚀", layout="wide")
st.title("🚀 Liton AI - রিয়েলিস্টিক ভিডিও মেকার ও AI অ্যাসিস্ট্যান্ট")

WIKI_API = "https://" + "commons." + "wikimedia.org/w/api.php"
WP_EN_API = "https://" + "en." + "wikipedia.org/w/api.php"
WP_BN_API = "https://" + "bn." + "wikipedia.org/w/api.php"
OPENVERSE_API = "https://" + "api." + "openverse.org/v1/images/"
ARCHIVE_API = "https://" + "archive." + "org/advancedsearch.php"
HEADERS = {"User-Agent": "LitonAIProStudio/3.0 (https://streamlit.io)"}

# বাংলা শব্দকে ইংরেজি ভিজ্যুয়াল কীওয়ার্ডে রূপান্তর (উইকিপিডিয়া ল্যাঙ্গুয়েজ লিংক দিয়ে)
def translate_to_english_keyword(text):
    if not re.search(r"[\u0980-\u09FF]", text):
        words = re.findall(r"[a-zA-Z]{3,}", text)
        return " ".join(words[:3]) if words else "nature"
    try:
        r = requests.get(WP_BN_API, params={"action": "query", "list": "search", "srsearch": text, "format": "json", "srlimit": 1}, headers=HEADERS, timeout=10).json()
        res = r.get("query", {}).get("search", [])
        if res:
            title = res[0]["title"]
            ll = requests.get(WP_BN_API, params={"action": "query", "prop": "langlinks", "lllang": "en", "titles": title, "format": "json"}, headers=HEADERS, timeout=10).json()
            for _, p in ll.get("query", {}).get("pages", {}).items():
                if "langlinks" in p:
                    return p["langlinks"][0]["*"]
    except Exception:
        pass
    return "cinematic nature"

# ১. প্রতিটি সিনের কথার সাথে মিল রেখে আলাদা স্ক্রিপ্ট ও আলাদা ভিজ্যুয়াল কীওয়ার্ড তৈরি
def create_synced_scenes(prompt):
    is_bengali = bool(re.search(r"[\u0980-\u09FF]", prompt))
    api_url = WP_BN_API if is_bengali else WP_EN_API
    base_en_kw = translate_to_english_keyword(prompt)

    try:
        r = requests.get(api_url, params={"action": "query", "list": "search", "srsearch": prompt, "format": "json", "srlimit": 1}, headers=HEADERS, timeout=15).json()
        search_res = r.get("query", {}).get("search", [])
        if search_res:
            title = search_res[0]["title"]
            ext_r = requests.get(api_url, params={"action": "query", "prop": "extracts", "exintro": True, "explaintext": True, "titles": title, "format": "json"}, headers=HEADERS, timeout=15).json()
            for _, p in ext_r.get("query", {}).get("pages", {}).items():
                text = p.get("extract", "")
                if text:
                    delimiter = "।" if is_bengali else "."
                    sentences = [s.strip() + delimiter for s in text.split(delimiter) if len(s.strip()) > 20][:3]
                    if len(sentences) >= 2:
                        # প্রতিটি সিনের কথার সাথে মিল রেখে আলাদা কীওয়ার্ড সেট করা
                        scenes = []
                        modifiers = ["close up", "landscape environment", "in action"]
                        for idx, sent in enumerate(sentences):
                            kw = f"{base_en_kw} {modifiers[idx % 3]}"
                            scenes.append({"text": sent, "keyword": kw})
                        return scenes, is_bengali
    except Exception:
        pass

    if is_bengali:
        scenes = [
            {"text": f"আজ আমরা সরাসরি দেখব {prompt}-এর বাস্তব রূপ ও অজানা সৌন্দর্য।", "keyword": f"{base_en_kw} view"},
            {"text": f"প্রকৃতি ও পরিবেশের সাথে {prompt}-এর রয়েছে এক গভীর ও নিবিড় সম্পর্ক।", "keyword": f"{base_en_kw} environment"},
            {"text": f"এই বাস্তব দৃশ্যগুলো আমাদের {prompt} সম্পর্কে নতুন করে ভাবতে শেখায়।", "keyword": f"{base_en_kw} nature"}
        ]
    else:
        scenes = [
            {"text": f"Today we witness the true reality and beauty of {prompt}.", "keyword": f"{base_en_kw} view"},
            {"text": f"Deep within its environment, {prompt} tells a remarkable story.", "keyword": f"{base_en_kw} environment"},
            {"text": f"These real moments show why {prompt} continues to amaze us.", "keyword": f"{base_en_kw} nature"}
        ]
    return scenes, is_bengali

# ২. আসল চলমান MP4 ভিডিও ফুটেজ (Archive.org + Wikimedia) এবং ব্যাকআপ মোশন ফটো
def get_real_synced_video(keyword, duration, scene_num):
    clean_kw = re.sub(r"[^\w\s]", "", keyword).strip() or "nature"

    # সোর্স ১: Archive.org ফ্রি রিয়েলিস্টিক MP4 ভিডিও ফুটেজ (কোনো Key লাগে না)
    try:
        q = f'({clean_kw}) AND mediatype:(movies) AND format:(MPEG4)'
        params = {"q": q, "fl[]": "identifier", "rows": 5, "page": 1, "output": "json"}
        res = requests.get(ARCHIVE_API, params=params, headers=HEADERS, timeout=15).json()
        docs = res.get("response", {}).get("docs", [])
        if docs:
            ident = docs[scene_num % len(docs)]["identifier"]
            meta = requests.get(f"https://archive.org{ident}", headers=HEADERS, timeout=15).json()
            for f_info in meta.get("files", []):
                fname = f_info.get("name", "")
                fsize = int(f_info.get("size", 999999999))
                if fname.endswith(".mp4") and fsize < 12_000_000:
                    vid_url = f"https://archive.org{ident}/{fname}"
                    v_r = requests.get(vid_url, headers=HEADERS, timeout=25)
                    if v_r.status_code == 200:
                        raw_p = f"arc_vid_{scene_num}.mp4"
                        with open(raw_p, "wb") as f:
                            f.write(v_r.content)
                        clip = VideoFileClip(raw_p).without_audio()
                        clip = clip.loop(duration=duration) if clip.duration < duration else clip.subclip(0, duration)
                        return clip.resize((854, 480)), "Real MP4 Video"
    except Exception:
        pass

    # সোর্স ২: Wikimedia Commons চলমান ভিডিও ফাইল
    try:
        params = {
            "action": "query", "generator": "search",
            "gsrsearch": f"filetype:video {clean_kw}",
            "gsrnamespace": 6, "gsrlimit": 5,
            "prop": "imageinfo", "iiprop": "url|size", "format": "json"
        }
        res = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=15).json()
        pages = list(res.get("query", {}).get("pages", {}).values())
        if pages:
            info = pages[scene_num % len(pages)].get("imageinfo", [{}])[0]
            vid_url = info.get("url", "")
            if vid_url and info.get("size", 0) < 15_000_000 and (vid_url.endswith(".webm") or vid_url.endswith(".mp4")):
                v_r = requests.get(vid_url, headers=HEADERS, timeout=25)
                if v_r.status_code == 200:
                    raw_p = f"wiki_vid_{scene_num}.webm"
                    with open(raw_p, "wb") as f:
                        f.write(v_r.content)
                    clip = VideoFileClip(raw_p).without_audio()
                    clip = clip.loop(duration=duration) if clip.duration < duration else clip.subclip(0, duration)
                    return clip.resize((854, 480)), "Wikimedia Real Video"
    except Exception:
        pass

    # সোর্স ৩: কণ্ঠের কথার সাথে মিল রেখে আসল ফটোগ্রাফ + সিনেম্যাটিক মোশন
    img_path = f"synced_photo_{scene_num}.jpg"
    got_img = False
    try:
        ov_res = requests.get(OPENVERSE_API, params={"q": clean_kw, "page_size": 5}, headers=HEADERS, timeout=15).json()
        results = ov_res.get("results", [])
        if results:
            chosen = results[scene_num % len(results)]
            img_url = chosen.get("url") or chosen.get("thumbnail")
            if img_url:
                img_r = requests.get(img_url, headers=HEADERS, timeout=15)
                if img_r.status_code == 200:
                    Image.open(BytesIO(img_r.content)).convert("RGB").resize((854, 480)).save(img_path)
                    got_img = True
    except Exception:
        pass

    if not got_img:
        img = Image.new("RGB", (854, 480), color=(25, 25, 25))
        img.save(img_path)

    base_clip = ImageClip(img_path).set_duration(duration)
    return base_clip.resize(lambda t: 1 + 0.05 * t), "Synced Motion Photo"

# ৩. ক্যারেক্টার-ভিত্তিক রিয়েলিস্টিক ভয়েস
async def generate_character_voice(text, is_bengali, scene_num, output_file):
    if is_bengali:
        characters = [
            {"voice": "bn-BD-NabanitaNeural", "rate": "+0%", "pitch": "+1Hz"},
            {"voice": "bn-BD-PradeepNeural", "rate": "-2%", "pitch": "+0Hz"},
            {"voice": "bn-BD-NabanitaNeural", "rate": "-4%", "pitch": "-2Hz"}
        ]
    else:
        characters = [
            {"voice": "en-US-JennyNeural", "rate": "+0%", "pitch": "+0Hz"},
            {"voice": "en-US-GuyNeural", "rate": "-2%", "pitch": "-1Hz"},
            {"voice": "en-US-ChristopherNeural", "rate": "-4%", "pitch": "-3Hz"}
        ]
    char = characters[scene_num % len(characters)]
    communicate = edge_tts.Communicate(text, char["voice"], rate=char["rate"], pitch=char["pitch"])
    await communicate.save(output_file)

# ৪. API Key ছাড়াই প্রশ্ন-উত্তরের AI Agent ফাংশন
def ask_free_knowledge_agent(question):
    is_bengali = bool(re.search(r"[\u0980-\u09FF]", question))
    api_url = WP_BN_API if is_bengali else WP_EN_API
    try:
        r = requests.get(api_url, params={"action": "query", "list": "search", "srsearch": question, "format": "json", "srlimit": 3}, headers=HEADERS, timeout=15).json()
        results = r.get("query", {}).get("search", [])
        if results:
            top_title = results[0]["title"]
            ext = requests.get(api_url, params={"action": "query", "prop": "extracts", "explaintext": True, "exintro": True, "titles": top_title, "format": "json"}, headers=HEADERS, timeout=15).json()
            for _, p in ext.get("query", {}).get("pages", {}).items():
                summary = p.get("extract", "")
                if summary:
                    return f"### 📌 {top_title}\n\n{summary}"
    except Exception:
        pass
    return "দুঃখিত, এই মুহূর্তে এই বিষয়ে সরাসরি তথ্য খুঁজে পাওয়া যায়নি। দয়া করে বিষয়টির মূল নাম লিখে আবার চেষ্টা করুন।"

# দুটি পূর্ণাঙ্গ ট্যাব: ভিডিও মেকার + AI Agent
tab1, tab2 = st.tabs(["🎬 রিয়েলিস্টিক ভিডিও মেকার", "🤖 প্রশ্ন-উত্তরের AI Agent"])

with tab1:
    st.subheader("শুধু প্রম্পট লিখুন—কণ্ঠের সাথে মিল রেখে আসল ভিডিও তৈরি হবে")
    prompt = st.text_area("ভিডিওর প্রম্পট লিখুন (বাংলা বা ইংরেজি)", placeholder="যেমন: বাঘ, মহাকাশ, সমুদ্রের ঢেউ, অথবা Forest waterfall", height=100)

    if st.button("🚀 রিয়েলিস্টিক ভিডিও তৈরি করুন", use_container_width=True):
        if not prompt.strip():
            st.error("দয়া করে প্রম্পট লিখুন!")
        else:
            try:
                with st.spinner("কণ্ঠের সাথে মিল রেখে দৃশ্য ও ভিডিও তৈরি হচ্ছে..."):
                    scenes, is_bn = create_synced_scenes(prompt.strip())
                    clips = []
                    for i, scene in enumerate(scenes):
                        audio_path = f"sync_v_{i}.mp3"
                        asyncio.run(generate_character_voice(scene["text"], is_bn, i, audio_path))
                        a_clip = AudioFileClip(audio_path)

                        v_clip, src_type = get_real_synced_video(scene["keyword"], a_clip.duration, i)
                        v_clip = v_clip.set_audio(a_clip)
                        clips.append(v_clip)
                        st.write(f"✅ **সিন {i+1} ({src_type}):** {scene['text']}")

                    final_video = concatenate_videoclips(clips, method="compose")
                    out_file = "liton_synced_realistic.mp4"
                    final_video.write_videofile(out_file, fps=20, codec="libx264", audio_codec="aac", preset="ultrafast", logger=None)

                st.success("আপনার রিয়েলিস্টিক ভিডিও তৈরি সম্পন্ন!")
                st.video(out_file)
                with open(out_file, "rb") as f:
                    st.download_button("📥 ভিডিও ডাউনলোড করুন", f, file_name="liton_realistic_video.mp4", use_container_width=True)
            except Exception as e:
                st.error(f"সমস্যা হয়েছে: {e}")

with tab2:
    st.subheader("যেকোনো বিষয় সম্পর্কে জানতে প্রশ্ন করুন (কোনো API Key লাগবে না)")
    user_q = st.text_area("আপনার প্রশ্ন বা বিষয় লিখুন", placeholder="যেমন: সৌরজগৎ, বাংলাদেশ, কৃত্রিম বুদ্ধিমত্তা", height=100)
    if st.button("উত্তর খুঁজুন", key="btn_free_agent"):
        if not user_q.strip():
            st.error("দয়া করে কিছু লিখুন!")
        else:
            with st.spinner("তথ্য খুঁজে গুছিয়ে উত্তর তৈরি হচ্ছে..."):
                st.markdown(ask_free_knowledge_agent(user_q.strip()))
