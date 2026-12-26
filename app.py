import streamlit as st
import requests
import urllib.parse
import edge_tts
import asyncio
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - All-in-One", page_icon="🚀", layout="wide")
st.title("🚀 Liton AI - ফ্রি অল-ইন-ওয়ান AI অ্যাসিস্ট্যান্ট ও ভিডিও মেকার")

groq_key = st.secrets.get("GROQ_API_KEY", "").strip()
IMAGE_API = "https://" + "image." + "pollinations.ai/prompt/"

def ask_smart_ai(prompt, system_role="You are Liton AI, an intelligent assistant. Always respond in pure, natural, grammatically correct Bengali (or English if asked). Never mix random foreign words or characters."):
    url = "https://groq.com"
    headers = {
        "Authorization": f"Bearer {groq_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": system_role},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.6
    }
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]

def generate_free_image(prompt, filename):
    encoded_prompt = urllib.parse.quote(prompt)
    url = f"{IMAGE_API}{encoded_prompt}?width=1024&height=1024&nologo=true"
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    with open(filename, "wb") as f:
        f.write(response.content)

async def generate_audio(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

tab1, tab2, tab3, tab4 = st.tabs(["🤖 সব কাজের AI Agent", "🎬 Text to Video", "🎨 Text to Image", "🎙️ Text to Voice"])

with tab1:
    st.subheader("আপনার যা প্রয়োজন তা লিখুন")
    user_task = st.text_area("কাজের নির্দেশ দিন")
    if st.button("কাজটি করুন", key="btn_agent"):
        if not groq_key:
            st.error("Streamlit Secrets-এ GROQ_API_KEY বসান!")
        elif not user_task:
            st.error("দয়া করে আপনার নির্দেশ লিখুন।")
        else:
            try:
                with st.spinner("Liton AI উত্তর লিখছে..."):
                    st.markdown(ask_smart_ai(user_task))
            except Exception as e:
                st.error(f"সমস্যা হয়েছে: {e}")

with tab2:
    st.subheader("টেক্সট থেকে অটোমেটিক ভিডিও তৈরি")
    topic = st.text_input("ভিডিওর বিষয় লিখুন", placeholder="যেমন: সফল হওয়ার ৩টি উপায়")
    v_lang = st.selectbox("ভাষা বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    if st.button("ভিডিও বানান", key="btn_vid"):
        if not groq_key or not topic:
            st.error("GROQ_API_KEY এবং ভিডিওর বিষয় দিন!")
        else:
            try:
                with st.spinner("১/৩: স্ক্রিপ্ট তৈরি হচ্ছে..."):
                    lang_name = "pure, natural Bengali" if "bn-BD" in v_lang else "clear English"
                    prompt = f"Write a meaningful 3-sentence video script about '{topic}' in {lang_name}. Write ONLY the 3 sentences, each on a new line, without numbers or extra words."
                    script_text = ask_smart_ai(prompt, system_role="You are a professional Bengali and English video scriptwriter.")
                    sentences = [s.strip() for s in script_text.split("\n") if s.strip()][:3]
                    st.write("**তৈরি হওয়া স্ক্রিপ্ট:**", sentences)

                with st.spinner("২/৩: ছবি ও ভয়েস তৈরি হচ্ছে..."):
                    voice_code = v_lang.split(" ")[0]
                    clips = []

                    for i, sentence in enumerate(sentences):
                        img_path = f"scene_{i}.jpg"
                        generate_free_image(f"Cinematic high quality digital art about {topic}, scene {i+1}", img_path)

                        audio_path = f"voice_{i}.mp3"
                        asyncio.run(generate_audio(sentence, voice_code, audio_path))

                        a_clip = AudioFileClip(audio_path)
                        i_clip = ImageClip(img_path).set_duration(a_clip.duration).set_audio(a_clip)
                        clips.append(i_clip)

                with st.spinner("৩/৩: ভিডিও রেন্ডার হচ্ছে..."):
                    final_video = concatenate_videoclips(clips, method="compose")
                    final_video.write_videofile("liton_video.mp4", fps=24, codec="libx264", audio_codec="aac")
                    st.success("ভিডিও তৈরি সম্পন্ন!")
                    st.video("liton_video.mp4")
                    with open("liton_video.mp4", "rb") as f:
                        st.download_button("ভিডিও ডাউনলোড করুন", f, file_name="liton_ai_video.mp4")
            except Exception as e:
                st.error(f"ভিডিও তৈরিতে সমস্যা হয়েছে: {e}")

with tab3:
    st.subheader("টেক্সট থেকে ছবি তৈরি")
    img_prompt = st.text_input("কী ধরনের ছবি চান ইংরেজিতে লিখুন", placeholder="A futuristic flying car, 4k realistic")
    if st.button("ছবি তৈরি করুন", key="btn_img"):
        if not img_prompt:
            st.error("ছবির বর্ণনা দিন।")
        else:
            try:
                with st.spinner("ছবি আঁকা হচ্ছে..."):
                    generate_free_image(img_prompt, "generated.jpg")
                    st.image("generated.jpg", caption=img_prompt)
                    with open("generated.jpg", "rb") as f:
                        st.download_button("ছবি ডাউনলোড করুন", f, file_name="liton_ai_image.jpg")
            except Exception as e:
                st.error(f"ছবি তৈরিতে সমস্যা হয়েছে: {e}")

with tab4:
    st.subheader("লেখা থেকে ভয়েস তৈরি")
    tts_text = st.text_area("যে লেখাটি অডিও করতে চান তা লিখুন")
    tts_voice = st.selectbox("কণ্ঠ বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    if st.button("ভয়েস তৈরি করুন", key="btn_tts"):
        if not tts_text:
            st.error("দয়া করে কিছু লিখুন।")
        else:
            try:
                with st.spinner("অডিও তৈরি হচ্ছে..."):
                    asyncio.run(generate_audio(tts_text, tts_voice.split(" ")[0], "speech.mp3"))
                    st.audio("speech.mp3")
                    with open("speech.mp3", "rb") as f:
                        st.download_button("অডিও ডাউনলোড করুন", f, file_name="liton_ai_voice.mp3")
            except Exception as e:
                st.error(f"অডিও তৈরিতে সমস্যা হয়েছে: {e}")
