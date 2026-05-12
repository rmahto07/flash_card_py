import streamlit as st
import random
import json
import urllib.request
import urllib.error

st.set_page_config(page_title="Flashcard Study App", page_icon="🧠", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700&display=swap');
* { font-family: 'Poppins', sans-serif; }
.card {
    background: linear-gradient(135deg, #667eea, #764ba2);
    border-radius: 20px; padding: 50px 30px; text-align: center;
    color: white; font-size: 1.5rem; font-weight: 600; margin: 20px 0;
    min-height: 180px; display: flex; align-items: center;
    justify-content: center; box-shadow: 0 10px 40px rgba(102,126,234,0.4);
}
.answer-card {
    background: linear-gradient(135deg, #11998e, #38ef7d);
    border-radius: 20px; padding: 50px 30px; text-align: center;
    color: white; font-size: 1.5rem; font-weight: 600; margin: 20px 0;
    min-height: 180px; display: flex; align-items: center;
    justify-content: center; box-shadow: 0 10px 40px rgba(17,153,142,0.4);
}
.score-box { background: #1e1e2e; border-radius: 12px; padding: 15px; text-align: center; color: white; margin: 5px; }
.ai-box { background: linear-gradient(135deg, #1a1a2e, #16213e); border: 2px solid #667eea; border-radius: 16px; padding: 20px; margin: 10px 0; }
.stButton > button { border-radius: 10px; font-weight: 600; padding: 0.5rem 1.5rem; width: 100%; }
</style>
""", unsafe_allow_html=True)

# Load API key from .streamlit/secrets.toml
try:
    OPENROUTER_API_KEY = st.secrets["OPENROUTER_API_KEY"]
except Exception:
    OPENROUTER_API_KEY = ""

if "flashcards" not in st.session_state:
    st.session_state.flashcards = [
        {"q": "What is Python?", "a": "A high-level programming language."},
        {"q": "What does HTML stand for?", "a": "HyperText Markup Language"},
        {"q": "What is a function?", "a": "A reusable block of code."},
    ]
if "show_answer"   not in st.session_state: st.session_state.show_answer   = False
if "current_index" not in st.session_state: st.session_state.current_index = 0
if "score"         not in st.session_state: st.session_state.score         = {"correct": 0, "wrong": 0}

def generate_flashcards_ai(topic, num=20):
    prompt = f"""Generate exactly {num} flashcard questions and answers about "{topic}".
Return ONLY a valid JSON array. No explanation. No markdown. No extra text.
Example:
[
  {{"q": "What is photosynthesis?", "a": "The process plants use to make food from sunlight."}}
]"""
    payload = {"model": "google/gemini-2.0-flash-001", "messages": [{"role": "user", "content": prompt}], "temperature": 0.7, "max_tokens": 3000}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url="https://openrouter.ai/api/v1/chat/completions", data=data,
        headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}", "Content-Type": "application/json",
                 "HTTP-Referer": "http://localhost:8501", "X-Title": "Flashcard Study App"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
        raw = result["choices"][0]["message"]["content"].strip()
        if "```" in raw:
            parts = raw.split("```")
            for part in parts:
                part = part.strip()
                if part.startswith("json"): part = part[4:].strip()
                if part.startswith("["): raw = part; break
        start = raw.find("["); end = raw.rfind("]") + 1
        if start == -1 or end == 0: raise Exception("AI did not return valid JSON.")
        cards = json.loads(raw[start:end])
        validated = [{"q": str(c["q"]), "a": str(c["a"])} for c in cards if isinstance(c, dict) and "q" in c and "a" in c]
        if not validated: raise Exception("No valid flashcards found.")
        return validated
    except urllib.error.HTTPError as e:
        error_body = e.read().decode()
        try: msg = json.loads(error_body).get("error", {}).get("message", error_body)
        except: msg = error_body
        raise Exception(f"API Error {e.code}: {msg}")
    except urllib.error.URLError as e: raise Exception(f"Network Error: {str(e.reason)}")
    except json.JSONDecodeError as e: raise Exception(f"Could not parse AI response: {str(e)}")

st.title("🧠 Flashcard Study App")
st.markdown("---")
tab1, tab2, tab3, tab4 = st.tabs(["📖 Study", "🤖 AI Generate", "➕ Add Cards", "📋 All Cards"])

with tab1:
    cards = st.session_state.flashcards
    if len(cards) == 0:
        st.info("No flashcards yet! Use AI Generate or Add Cards.")
    else:
        c1, c2, c3 = st.columns(3)
        with c1: st.markdown(f'<div class="score-box">✅ Correct<br><b style="font-size:1.5rem;color:#38ef7d">{st.session_state.score["correct"]}</b></div>', unsafe_allow_html=True)
        with c2: st.markdown(f'<div class="score-box">❌ Wrong<br><b style="font-size:1.5rem;color:#ef4444">{st.session_state.score["wrong"]}</b></div>', unsafe_allow_html=True)
        with c3:
            total = st.session_state.score["correct"] + st.session_state.score["wrong"]
            pct = int(st.session_state.score["correct"] / total * 100) if total > 0 else 0
            st.markdown(f'<div class="score-box">🎯 Score<br><b style="font-size:1.5rem;color:#667eea">{pct}%</b></div>', unsafe_allow_html=True)
        idx = st.session_state.current_index % len(cards); card = cards[idx]
        st.markdown(f"### Card {idx + 1} / {len(cards)}")
        st.markdown(f'<div class="card">❓ {card["q"]}</div>', unsafe_allow_html=True)
        if st.button("👁️ Show / Hide Answer"): st.session_state.show_answer = not st.session_state.show_answer
        if st.session_state.show_answer:
            st.markdown(f'<div class="answer-card">✅ {card["a"]}</div>', unsafe_allow_html=True)
            st.markdown("### Did you get it right?")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("✅ Yes"):
                    st.session_state.score["correct"] += 1; st.session_state.current_index += 1; st.session_state.show_answer = False; st.rerun()
            with col2:
                if st.button("❌ No"):
                    st.session_state.score["wrong"] += 1; st.session_state.current_index += 1; st.session_state.show_answer = False; st.rerun()
        st.markdown("---")
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("⬅️ Previous"):
                st.session_state.current_index = max(0, st.session_state.current_index - 1); st.session_state.show_answer = False; st.rerun()
        with col2:
            if st.button("🔀 Shuffle"):
                st.session_state.current_index = random.randint(0, len(cards) - 1); st.session_state.show_answer = False; st.rerun()
        with col3:
            if st.button("➡️ Next"):
                st.session_state.current_index += 1; st.session_state.show_answer = False; st.rerun()
        if st.button("🔄 Reset Score"):
            st.session_state.score = {"correct": 0, "wrong": 0}; st.session_state.current_index = 0; st.rerun()

with tab2:
    st.subheader("🤖 AI Flashcard Generator")
    st.markdown('<div class="ai-box">', unsafe_allow_html=True)
    if not OPENROUTER_API_KEY:
        st.error("⚠️ API key not found! Add it to .streamlit/secrets.toml")
    else:
        topic = st.text_input("📚 Enter Topic", placeholder="Python, World War 2, Human Body...")
        num_cards = st.slider("Number of Flashcards", min_value=5, max_value=20, value=10, step=5)
        replace = st.checkbox("Replace existing cards", value=False)
        if st.button("✨ Generate Flashcards"):
            if not topic.strip(): st.warning("Please enter a topic!")
            else:
                with st.spinner(f"🤖 Generating {num_cards} flashcards about '{topic}'..."):
                    try:
                        new_cards = generate_flashcards_ai(topic.strip(), num_cards)
                        if replace: st.session_state.flashcards = new_cards
                        else: st.session_state.flashcards.extend(new_cards)
                        st.session_state.current_index = 0; st.session_state.show_answer = False
                        st.success(f"✅ {len(new_cards)} flashcards generated about **{topic}**!")
                        st.markdown("**Preview (first 3):**")
                        for i, c in enumerate(new_cards[:3]):
                            st.markdown(f"**Q{i+1}:** {c['q']}"); st.markdown(f"**A:** {c['a']}"); st.markdown("---")
                        st.info("👆 Go to 📖 Study tab!")
                    except Exception as e: st.error(str(e))
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown("### 💡 Topic Ideas")
    ideas = ["Python Programming","Machine Learning","Indian History","Human Anatomy","World Geography","Data Structures","Chemistry Basics","English Grammar","Maths Formulas","General Knowledge"]
    col1, col2 = st.columns(2)
    for i, idea in enumerate(ideas):
        with (col1 if i % 2 == 0 else col2): st.markdown(f"• {idea}")

with tab3:
    st.subheader("➕ Add Flashcard")
    question = st.text_input("Question", placeholder="What is AI?")
    answer = st.text_area("Answer", placeholder="Artificial Intelligence", height=100)
    if st.button("💾 Save Flashcard"):
        if question.strip() and answer.strip():
            st.session_state.flashcards.append({"q": question.strip(), "a": answer.strip()}); st.success(f"✅ Card added! Total: {len(st.session_state.flashcards)}")
        else: st.warning("Fill in both fields.")
    st.markdown("---")
    st.subheader("📦 Bulk Import")
    st.markdown("Format: `Question | Answer` — one per line")
    bulk = st.text_area("Paste here", placeholder="What is AI? | Artificial Intelligence\nWhat is ML? | Machine Learning", height=150)
    if st.button("📥 Import Cards"):
        lines = [l.strip() for l in bulk.strip().split("\n") if "|" in l]
        if lines:
            for line in lines:
                q, a = line.split("|", 1); st.session_state.flashcards.append({"q": q.strip(), "a": a.strip()})
            st.success(f"✅ Imported {len(lines)} cards!")
        else: st.warning("Use format: Question | Answer")

with tab4:
    st.subheader(f"📋 All Flashcards ({len(st.session_state.flashcards)} total)")
    if not st.session_state.flashcards: st.info("No cards yet!")
    else:
        for i, card in enumerate(st.session_state.flashcards):
            with st.expander(f"Card {i+1}: {card['q'][:60]}"):
                st.markdown(f"**Q:** {card['q']}"); st.markdown(f"**A:** {card['a']}")
                if st.button("🗑️ Delete", key=f"delete_{i}"):
                    st.session_state.flashcards.pop(i); st.rerun()
        if st.button("🗑️ Delete ALL Cards"):
            st.session_state.flashcards = []; st.session_state.current_index = 0; st.session_state.score = {"correct": 0, "wrong": 0}; st.rerun()
