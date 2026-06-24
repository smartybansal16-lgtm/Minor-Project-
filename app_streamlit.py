import streamlit as st
import os
from google import genai
from google.genai import types

# 1. Page Configuration & Styling (Dark Fantasy Theme)
st.set_page_config(page_title="Agentic D&D Game Master", page_icon="⚔️", layout="centered")

# Inject custom CSS to make it look like a medieval terminal
st.markdown("""
    <style>
    .stApp {
        background-color: #120e0b;
        color: #d4b28c;
        font-family: 'Courier New', Courier, monospace;
    }
    h1 {
        color: #f4d068 !important;
        text-shadow: 0 0 8px rgba(244, 208, 104, 0.4);
        letter-spacing: 2px;
        text-align: center;
    }
    .stChatMessage {
        border-radius: 6px;
        padding: 10px;
        margin-bottom: 10px;
    }
    </style>
""", unsafe_allow_html=True)

st.title("⚔️ AGENTIC GAME MASTER ⚔️")

# 2. Game Rules & Settings
SYSTEM_PROMPT = """You are an expert tabletop Game Master running an immersive dark fantasy text RPG. 
Describe scenes vividly using sensory details. Judge player actions realistically—actions can succeed or fail. 
Never decide the player's choices for them. Always end your turn by describing the immediate situation and waiting for their action."""

WORLD_LORE = {
    "tavern": "The Drunken Dragon Tavern: Smells of stale ale and roasted boar. A cloaked rogue sits in the corner playing with a dagger.",
    "forest": "The Whispering Woods: Twisted, ancient trees blot out the sky. A thick violet mist crawls along the damp ground.",
    "keep": "The Ruined Keep: Sunken stone battlements crumbling into a black ravine. The cellar doors pulse with a faint, cold blue light."
}

def get_relevant_context(player_input):
    text = player_input.lower()
    for keyword, lore in WORLD_LORE.items():
        if keyword in text:
            return f"\n[LOCATION CONTEXT: {lore}]\n"
    return ""

# 3. Initialize Gemini Client
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    st.error("❌ Error: GEMINI_API_KEY environment variable not set. Please set it in your terminal.")
    st.stop()

ai_client = genai.Client(api_key=api_key)

# 4. Initialize Streamlit Session Memory (keeps data alive when the page reruns)
if "game_memory" not in st.session_state:
    st.session_state.game_memory = [
        {"role": "user", "content": SYSTEM_PROMPT},
        {"role": "model", "content": "The realm awaits. I am ready to guide your journey."}
    ]
if "display_history" not in st.session_state:
    # This keeps track of what to show on screen (ignoring the hidden system prompt rules)
    st.session_state.display_history = [
        {"role": "model", "content": "You stand at a misty crossroads. To your north lies a dimly lit Tavern, to your east a Dark Forest, and to your south a Ruined Keep. Where do you go and what do you do?"}
    ]

# 5. Render Chat History on Screen
for msg in st.session_state.display_history:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# 6. Handle New Player Actions
if user_action := st.chat_input("Type your action here... (e.g., Go north into the tavern)"):
    
    # Display player action immediately
    with st.chat_message("user"):
        st.write(user_action)
    st.session_state.display_history.append({"role": "user", "content": user_action})

    # Build the payload for Gemini
    context = get_relevant_context(user_action)
    compiled_message = f"{context}Player Action: {user_action}"
    st.session_state.game_memory.append({"role": "user", "content": compiled_message})

    # Budget history memory window
    if len(st.session_state.game_memory) > 15:
        st.session_state.game_memory = [st.session_state.game_memory[0], st.session_state.game_memory[1]] + st.session_state.game_memory[-8:]

    # Get GM Response with a nice loading spinner
    with st.chat_message("model"):
        with st.spinner("The Game Master is orchestrating the world..."):
            try:
                formatted_contents = [
                    types.Content(role=m["role"], parts=[types.Part.from_text(text=m["content"])]) 
                    for m in st.session_state.game_memory
                ]
                
                response = ai_client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=formatted_contents
                )
                
                gm_reply = response.text
                st.write(gm_reply)
                
                # Save to history
                st.session_state.game_memory.append({"role": "model", "content": gm_reply})
                st.session_state.display_history.append({"role": "model", "content": gm_reply})
                
            except Exception as e:
                st.error(f"❌ The connection fractured: {str(e)}")