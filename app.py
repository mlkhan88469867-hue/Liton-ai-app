import streamlit as st
import requests
import urllib.parse
import edge_tts
import asyncio
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="Liton AI - All-in-One", page_icon="🚀", layout="wide")
st.title("🚀 Liton AI - ফ্রি অল-ইন-ওয়ান AI অ্যাসিস্ট্যান্ট ও ভিডিও মেকার")

# সঠিক API লিংক (text.pollinations.ai) এবং পরিষ্কার উত্তরের নির্দেশনা
def ask_free_ai(prompt, system_role="You are Liton AI, a smart and helpful assistant. Always reply in clear, natural, well-structured language matching the user's language (Bengali or English). Use bullet points and short paragraphs so it is easy to read."):
    url = "https://pollinations.ai"
    payload = {
        "messages": [
            {"role": "system", "content": system_role},
            {"role": "user", "content": prompt}
        ],
        "model": "openai"
    }
    response = requests.post(url, json=payload, timeout=60)
    response.raise_for_status()
    return response.text

# সঠিক API লিংক (image.pollinations.ai) দিয়ে ফ্রি ছবি তৈরি
def generate_free_image(prompt, filename):
    encoded_prompt = urllib.parse.quote(prompt)
    url = f"https://pollinations.ai{encoded_prompt}?width=1024&height=1024&nologo=true"
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    with open(filename, "wb") as f:
        f.write(response.content)

# ফ্রি ভয়েস জেনারেশন
async def generate_audio(text, voice, output_file):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_file)

tab1, tab2, tab3, tab4 = st.tabs(["🤖 সব কাজের AI Agent", "🎬 Text to Video", "🎨 Text to Image", "🎙️ Text to Voice"])

with tab1:
    st.subheader("আপনার যা প্রয়োজন তা লিখুন")
    user_task = st.text_area("কাজের নির্দেশ দিন (যেমন: ইমেইল লেখা, কোডিং, আইডিয়া বা যেকোনো প্রশ্ন)")
    if st.button("কাজটি করুন", key="btn_agent"):
        if not user_task:
            st.error("দয়া করে আপনার নির্দেশ লিখুন।")
        else:
            try:
                with st.spinner("AI সুন্দরভাবে গুছিয়ে উত্তর লিখছে..."):
                    answer = ask_free_ai(user_task)
                    st.markdown(answer)
            except Exception as e:
                st.error(f"সাময়িক সমস্যা হয়েছে, আবার চেষ্টা করুন: {e}")

with tab2:
    st.subheader("টেক্সট থেকে অটোমেটিক ভিডিও তৈরি")
    topic = st.text_input("ভিডিওর বিষয় লিখুন", placeholder="যেমন: সফল হওয়ার ৩টি উপায়")
    v_lang = st.selectbox("ভাষা বেছে নিন", ["bn-BD-NabanitaNeural (বাংলা নারী)", "bn-BD-PradeepNeural (বাংলা পুরুষ)", "en-US-AriaNeural (English)"])
    if st.button("ভিডিও বানান", key="btn_vid"):
        if not topic:
            st.error("ভিডিওর বিষয় লিখুন!")
        else:
            try:
                with st.spinner("১/৩: এআই ভিডিওর স্ক্রিপ্ট লিখছে..."):
                    lang_name = "natural, clear Bengali" if "bn-BD" in v_lang else "clear English"
                    prompt = f"Write a meaningful, well-structured 3-sentence video script about '{topic}' in {lang_name}. Write ONLY the 3 sentences, each on a new line, without numbers, symbols, or extra words."
                    script_text = ask_free_ai(prompt, system_role="You are an expert video scriptwriter. Write clean, meaningful sentences.")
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
