#UI is good but CSV not working

import streamlit as st
import os
import time
import json
import hashlib
import pandas as pd
import sqlite3
from PIL import Image
from PyPDF2 import PdfReader
import google.generativeai as genai
import docx
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains.question_answering import load_qa_chain
from langchain.prompts import PromptTemplate
from dotenv import load_dotenv
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go
import asyncio
import nest_asyncio

# Fix for event loop issues
nest_asyncio.apply()

load_dotenv()

# Set page config ONLY ONCE at the very beginning
st.set_page_config(
    page_title="Elite MultiModal AI Platform",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Configure Google AI
try:
    genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
except Exception as e:
    st.error(f"Google AI configuration error: {str(e)}")

# Global AI Models - Initialize once and reuse
@st.cache_resource
def get_ai_models():
    """Initialize and cache AI models"""
    try:
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise Exception("Google API Key not found")
        
        gemini_model = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            temperature=0.3,
            google_api_key=api_key
        )
        
        gemini_vision = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        embeddings = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001",
            google_api_key=api_key
        )
        
        return gemini_model, gemini_vision, embeddings, True
    except Exception as e:
        st.error(f"Error initializing AI models: {str(e)}")
        return None, None, None, False

class ModernAuthManager:
    def __init__(self):
        self.users_file = "users_db.json"
        self.ensure_users_file()
    
    def ensure_users_file(self):
        if not os.path.exists(self.users_file):
            with open(self.users_file, 'w') as f:
                json.dump({}, f)
    
    def hash_password(self, password):
        salt = "modern_ai_platform_2025"
        return hashlib.sha256((password + salt).encode()).hexdigest()
    
    def register_user(self, username, password, email, full_name):
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
            
            if username in users:
                return False, "Username already exists!"
            
            users[username] = {
                "password": self.hash_password(password),
                "email": email,
                "full_name": full_name,
                "created_at": datetime.now().isoformat(),
                "login_count": 0,
                "csv_queries": 0,
                "document_queries": 0,
                "image_queries": 0
            }
            
            with open(self.users_file, 'w') as f:
                json.dump(users, f, indent=4)
            
            return True, "Account created successfully!"
        except Exception as e:
            return False, f"Registration failed: {str(e)}"
    
    def login_user(self, username, password):
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
            
            if username not in users:
                return False, "Username not found!"
            
            if users[username]["password"] != self.hash_password(password):
                return False, "Invalid password!"
            
            users[username]["login_count"] += 1
            users[username]["last_login"] = datetime.now().isoformat()
            
            with open(self.users_file, 'w') as f:
                json.dump(users, f, indent=4)
            
            return True, f"Welcome back, {users[username]['full_name']}!"
        except Exception as e:
            return False, f"Login failed: {str(e)}"
    
    def get_user_info(self, username):
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
            return users.get(username, {})
        except:
            return {}
    
    def update_user_stats(self, username, stat_type):
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
            
            if username in users and stat_type in users[username]:
                users[username][stat_type] += 1
                
                with open(self.users_file, 'w') as f:
                    json.dump(users, f, indent=4)
        except:
            pass

class ModernMultiModalPlatform:
    def __init__(self):
        self.auth_manager = ModernAuthManager()
        self.initialize_session_state()
        
        # Get AI models from cache
        self.gemini_model, self.gemini_vision, self.embeddings, self.models_ready = get_ai_models()
        
        # Apply CSS immediately
        self.apply_full_black_css()
    
    def initialize_session_state(self):
        defaults = {
            'authenticated': False,
            'username': '',
            'current_page': 'csv',
            'messages': [],
            'current_image': None,
            'document_vector_store': None,
            'processed_files': [],
            'csv_data': None,
            'csv_file_name': '',
            'db_name': 'analytics_db',
            'table_name': 'data_table'
        }
        
        for key, default_value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = default_value

    def apply_full_black_css(self):
        st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Poppins:wght@300;400;500;600;700&display=swap');
        
        :root {
            --primary-gradient: linear-gradient(135deg, #333333 0%, #1a1a1a 100%);
            --secondary-gradient: linear-gradient(135deg, #444444 0%, #222222 100%);
            --success-gradient: linear-gradient(135deg, #333333 0%, #1a1a1a 100%);
            --bg-gradient: #000000;
            --text-primary: #ffffff;
            --text-secondary: #cccccc;
            --text-muted: #999999;
            --bg-black: #000000;
            --bg-darker: #0a0a0a;
            --bg-card: #111111;
            --bg-card-hover: #1a1a1a;
            --border-color: #333333;
            --shadow-sm: 0 1px 3px 0 rgba(255, 255, 255, 0.1), 0 1px 2px 0 rgba(255, 255, 255, 0.06);
            --shadow-md: 0 4px 6px -1px rgba(255, 255, 255, 0.1), 0 2px 4px -1px rgba(255, 255, 255, 0.06);
            --shadow-lg: 0 10px 15px -3px rgba(255, 255, 255, 0.1), 0 4px 6px -2px rgba(255, 255, 255, 0.05);
            --shadow-xl: 0 20px 25px -5px rgba(255, 255, 255, 0.1), 0 10px 10px -5px rgba(255, 255, 255, 0.04);
        }
        
        /* Global Black Theme - Everything Black */
        html, body, [data-testid="stAppViewContainer"] {
            background-color: #000000 !important;
            color: #ffffff !important;
        }
        
        .main {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: #000000 !important;
            min-height: 100vh;
            color: #ffffff !important;
        }
        
        /* Streamlit App Background - Pure Black */
        .stApp {
            background: #000000 !important;
        }
        
        [data-testid="stAppViewContainer"] > .main {
            background: #000000 !important;
        }
        
        [data-testid="stHeader"] {
            background: #000000 !important;
        }
        
        [data-testid="stToolbar"] {
            background: #000000 !important;
        }
        
        [data-testid="stSidebar"] {
            background: #000000 !important;
        }
        
        /* Hide Streamlit Elements */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        .stDeployButton {display:none;}
        
        /* Modern Header - Pure Black */
        .modern-header {
            background: #000000;
            padding: 4rem 2rem;
            border-radius: 0 0 3rem 3rem;
            text-align: center;
            margin: -1rem -1rem 3rem -1rem;
            box-shadow: 0 4px 20px rgba(255, 255, 255, 0.1);
            position: relative;
            overflow: hidden;
            border: 2px solid #333333;
        }
        
        .modern-header::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: radial-gradient(circle at 50% 50%, rgba(255,255,255,0.05) 0%, transparent 50%);
            opacity: 0.3;
        }
        
        .modern-header h1 {
            color: #ffffff;
            font-size: 3.5rem;
            font-weight: 800;
            margin: 0;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.8);
            font-family: 'Poppins', sans-serif;
            position: relative;
            z-index: 1;
        }
        
        .modern-header p {
            color: #cccccc;
            font-size: 1.3rem;
            margin: 1rem 0 0 0;
            font-weight: 400;
            position: relative;
            z-index: 1;
        }
        
        /* Authentication Container - Black */
        .auth-container {
            max-width: 450px;
            margin: 2rem auto;
            background: #000000;
            border-radius: 2rem;
            box-shadow: 0 8px 32px rgba(255, 255, 255, 0.1);
            overflow: hidden;
            border: 2px solid #333333;
        }
        
        .auth-header {
            background: #111111;
            padding: 2rem;
            text-align: center;
            color: #ffffff;
            border-bottom: 1px solid #333333;
        }
        
        .auth-header h2 {
            margin: 0;
            font-size: 1.8rem;
            font-weight: 600;
            color: #ffffff;
        }
        
        .auth-form {
            padding: 2.5rem;
            background: #000000;
        }
        
        /* Modern Cards - Black */
        .modern-card {
            background: #000000;
            border-radius: 1.5rem;
            padding: 2rem;
            margin: 1rem 0;
            box-shadow: 0 8px 32px rgba(255, 255, 255, 0.1);
            border: 2px solid #333333;
            transition: all 0.3s ease;
            color: #ffffff;
        }
        
        .modern-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 12px 40px rgba(255, 255, 255, 0.15);
            background: #0a0a0a;
            border-color: #555555;
        }
        
        .card-header {
            display: flex;
            align-items: center;
            margin-bottom: 1.5rem;
        }
        
        .card-icon {
            width: 3rem;
            height: 3rem;
            border-radius: 1rem;
            background: #333333;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-right: 1rem;
            font-size: 1.5rem;
            color: #ffffff;
            border: 1px solid #555555;
        }
        
        .card-title {
            font-size: 1.5rem;
            font-weight: 600;
            color: #ffffff;
            margin: 0;
        }
        
        .card-description {
            color: #cccccc;
            line-height: 1.6;
            font-size: 1rem;
        }
        
        /* Top Navigation Bar */
        .top-nav {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #111111;
            padding: 1rem 2rem;
            border-radius: 1rem;
            margin-bottom: 2rem;
            border: 2px solid #333333;
        }
        
        .nav-tabs {
            display: flex;
            gap: 1rem;
        }
        
        .logout-container {
            margin-left: auto;
        }
        
        /* Modern Buttons - Black Theme */
        .stButton > button {
            background: #222222 !important;
            color: #ffffff !important;
            border: 2px solid #444444 !important;
            border-radius: 1rem !important;
            padding: 0.75rem 2rem !important;
            font-weight: 600 !important;
            font-size: 1rem !important;
            transition: all 0.3s ease !important;
            box-shadow: 0 4px 12px rgba(255, 255, 255, 0.1) !important;
        }
        
        .stButton > button:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 6px 20px rgba(255, 255, 255, 0.15) !important;
            background: #333333 !important;
            border-color: #666666 !important;
        }
        
        /* Form Styling - Black Theme */
        .stTextInput > div > div > input {
            border-radius: 1rem !important;
            border: 2px solid #333333 !important;
            padding: 1rem !important;
            font-size: 1rem !important;
            transition: all 0.3s ease !important;
            background-color: #000000 !important;
            color: #ffffff !important;
        }
        
        .stTextInput > div > div > input:focus {
            border-color: #666666 !important;
            box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.1) !important;
            background-color: #0a0a0a !important;
        }
        
        .stTextInput label {
            color: #ffffff !important;
        }
        
        /* File Uploader - Black Theme */
        .stFileUploader > div {
            border-radius: 1rem !important;
            border: 2px dashed #333333 !important;
            padding: 2rem !important;
            text-align: center !important;
            transition: all 0.3s ease !important;
            background-color: #000000 !important;
            color: #ffffff !important;
        }
        
        .stFileUploader > div:hover {
            border-color: #666666 !important;
            background: #0a0a0a !important;
        }
        
        .stFileUploader label {
            color: #ffffff !important;
        }
        
        /* Metrics - Black Theme */
        .metric-card {
            background: #000000;
            border-radius: 1rem;
            padding: 1.5rem;
            text-align: center;
            box-shadow: 0 4px 20px rgba(255, 255, 255, 0.1);
            border: 2px solid #333333;
            transition: all 0.3s ease;
        }
        
        .metric-card:hover {
            background: #0a0a0a;
            border-color: #555555;
            transform: translateY(-2px);
        }
        
        .metric-value {
            font-size: 2rem;
            font-weight: 700;
            color: #ffffff;
            margin: 0;
        }
        
        .metric-label {
            color: #cccccc;
            font-size: 0.9rem;
            margin: 0.5rem 0 0 0;
            font-weight: 500;
        }
        
        /* Data Table - Black Theme */
        .stDataFrame {
            border-radius: 1rem !important;
            overflow: hidden !important;
            box-shadow: 0 4px 20px rgba(255, 255, 255, 0.1) !important;
            background: #000000 !important;
            border: 2px solid #333333 !important;
        }
        
        .stDataFrame table {
            background-color: #000000 !important;
            color: #ffffff !important;
        }
        
        .stDataFrame th {
            background-color: #111111 !important;
            color: #ffffff !important;
            border-color: #333333 !important;
        }
        
        .stDataFrame td {
            background-color: #000000 !important;
            color: #ffffff !important;
            border-color: #333333 !important;
        }
        
        /* Tab Colors - Black Theme */
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem !important;
            background: #000000 !important;
            padding: 0.5rem !important;
            border-radius: 1rem !important;
            border: 2px solid #333333 !important;
        }
        
        .stTabs [data-baseweb="tab"] {
            background: #222222 !important;
            color: #ffffff !important;
            border-radius: 1rem !important;
            padding: 1rem 2rem !important;
            font-weight: 600 !important;
            border: 1px solid #444444 !important;
            transition: all 0.3s ease !important;
            box-shadow: 0 2px 8px rgba(255, 255, 255, 0.1) !important;
        }
        
        .stTabs [data-baseweb="tab"]:hover {
            background: #333333 !important;
            border-color: #666666 !important;
        }
        
        .stTabs [aria-selected="true"] {
            background: #444444 !important;
            color: #ffffff !important;
            box-shadow: 0 4px 12px rgba(255, 255, 255, 0.2) !important;
            border-color: #777777 !important;
        }
        
        /* Success/Error Messages */
        .stSuccess {
            background: #222222 !important;
            color: #ffffff !important;
            border-radius: 1rem !important;
            border: 2px solid #444444 !important;
        }
        
        .stError {
            background: #330000 !important;
            color: #ffffff !important;
            border-radius: 1rem !important;
            border: 2px solid #660000 !important;
        }
        
        .stInfo {
            background: #111111 !important;
            color: #ffffff !important;
            border-radius: 1rem !important;
            border: 2px solid #333333 !important;
        }
        
        .stWarning {
            background: #333300 !important;
            color: #ffffff !important;
            border-radius: 1rem !important;
            border: 2px solid #666600 !important;
        }
        
        /* Chat Messages - Black Theme */
        .stChatMessage {
            background-color: #111111 !important;
            border: 2px solid #333333 !important;
            border-radius: 1rem !important;
            color: #ffffff !important;
        }
        
        /* Markdown Headers - White Text */
        h1, h2, h3, h4, h5, h6 {
            color: #ffffff !important;
        }
        
        p {
            color: #ffffff !important;
        }
        
        /* Loading Spinner - Black Theme */
        .stSpinner > div {
            border-color: #ffffff !important;
        }
        
        /* Footer - Black Theme */
        .modern-footer {
            text-align: center;
            padding: 3rem 2rem;
            color: #cccccc;
            background: #000000;
            border-radius: 3rem 3rem 0 0;
            margin: 3rem -1rem -1rem -1rem;
            box-shadow: 0 -4px 20px rgba(255, 255, 255, 0.1);
            border: 2px solid #333333;
        }
        
        /* Status indicators */
        .status-indicator {
            display: inline-block;
            padding: 0.5rem 1rem;
            border-radius: 0.5rem;
            font-size: 0.9rem;
            font-weight: 600;
            margin: 0.5rem 0;
        }
        
        .status-ready {
            background: #004400;
            color: #00ff00;
            border: 1px solid #00aa00;
        }
        
        .status-error {
            background: #440000;
            color: #ff0000;
            border: 1px solid #aa0000;
        }
        </style>
        """, unsafe_allow_html=True)

    def render_modern_landing_page(self):
        # Modern Header
        st.markdown("""
        <div class="modern-header">
            <h1>🚀 Elite MultiModal AI Platform</h1>
            <p>Advanced AI-Powered Analytics • CSV Intelligence • Document Processing • Vision AI</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Authentication Section
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            st.markdown('<div class="auth-container">', unsafe_allow_html=True)
            
            tab1, tab2 = st.tabs(["🔐 Sign In", "✨ Create Account"])
            
            with tab1:
                self.render_modern_login_form()
            
            with tab2:
                self.render_modern_register_form()
            
            st.markdown('</div>', unsafe_allow_html=True)
        
        # Feature Cards
        st.markdown("### 🌟 Platform Features")
        
        col1, col2, col3 = st.columns(3)
        
        features = [
            ("📊", "CSV Analytics", "Intelligent data analysis with natural language queries and auto-generated visualizations"),
            ("📄", "Document Intelligence", "Advanced PDF and Word processing with semantic search and Q&A capabilities"),
            ("🖼️", "Vision AI", "State-of-the-art image analysis, OCR, and visual understanding powered by Gemini")
        ]
        
        for i, (icon, title, desc) in enumerate(features):
            with [col1, col2, col3][i]:
                st.markdown(f"""
                <div class="modern-card">
                    <div class="card-header">
                        <div class="card-icon">{icon}</div>
                        <h3 class="card-title">{title}</h3>
                    </div>
                    <p class="card-description">{desc}</p>
                </div>
                """, unsafe_allow_html=True)
        
        # Footer
        st.markdown("""
        <div class="modern-footer">
            <p>© 2025 Elite AI Corporation. All rights reserved. | Built with ❤️ using Streamlit & Google AI</p>
        </div>
        """, unsafe_allow_html=True)
    
    def render_modern_login_form(self):
        st.markdown('<div class="auth-form">', unsafe_allow_html=True)
        
        st.markdown("### 🔐 Welcome Back")
        st.markdown("*Sign in to access your AI-powered analytics platform*")
        
        with st.form("modern_login_form", clear_on_submit=False):
            username = st.text_input("👤 Username", placeholder="Enter your username")
            password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
            
            submitted = st.form_submit_button("🚀 Sign In")
            
            if submitted:
                if username and password:
                    success, message = self.auth_manager.login_user(username, password)
                    if success:
                        st.session_state.authenticated = True
                        st.session_state.username = username
                        st.success(message)
                        
                        # Show model status
                        if self.models_ready:
                            st.success("🤖 AI Models: Ready and loaded!")
                        else:
                            st.error("⚠️ AI Models: Failed to load. Please check your Google API key.")
                        
                        time.sleep(2)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Please fill in all fields!")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    def render_modern_register_form(self):
        st.markdown('<div class="auth-form">', unsafe_allow_html=True)
        
        st.markdown("### ✨ Join Elite Platform")
        st.markdown("*Create your account and start exploring AI-powered analytics*")
        
        with st.form("modern_register_form", clear_on_submit=False):
            full_name = st.text_input("👤 Full Name", placeholder="Enter your full name")
            username = st.text_input("🧑‍💼 Username", placeholder="Choose a username")
            email = st.text_input("📧 Email", placeholder="Enter your email address")
            password = st.text_input("🔒 Password", type="password", placeholder="Create a password")
            confirm_password = st.text_input("🔐 Confirm Password", type="password", placeholder="Confirm your password")
            
            submitted = st.form_submit_button("✨ Create Account")
            
            if submitted:
                if all([full_name, username, email, password, confirm_password]):
                    if password != confirm_password:
                        st.error("Passwords don't match!")
                    elif len(password) < 6:
                        st.error("Password must be at least 6 characters!")
                    else:
                        success, message = self.auth_manager.register_user(username, password, email, full_name)
                        if success:
                            st.success(message)
                        else:
                            st.error(message)
                else:
                    st.error("Please fill in all fields!")
        
        st.markdown('</div>', unsafe_allow_html=True)

    def render_modern_dashboard(self):
        # Dashboard Header
        user_info = self.auth_manager.get_user_info(st.session_state.username)
        
        st.markdown(f"""
        <div class="modern-header">
            <h1>👋 Welcome, {user_info.get('full_name', st.session_state.username)}</h1>
            <p>Elite MultiModal AI Dashboard • Advanced Analytics & Intelligence</p>
        </div>
        """, unsafe_allow_html=True)
        
        # AI Model Status Display
        if self.models_ready:
            st.markdown('<div class="status-indicator status-ready">🤖 AI Models: ✅ Ready and Operational</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="status-indicator status-error">🤖 AI Models: ❌ Not Available</div>', unsafe_allow_html=True)
        
        # Top Navigation with Logout in Top Right
        st.markdown('<div class="top-nav">', unsafe_allow_html=True)
        
        # Navigation Tabs
        col1, col2, col3, col4 = st.columns([1, 1, 1, 3])
        
        with col1:
            if st.button("📊 CSV Analytics"):
                st.session_state.current_page = 'csv'
        
        with col2:
            if st.button("📄 Documents"):
                st.session_state.current_page = 'documents'
        
        with col3:
            if st.button("🖼️ Images"):
                st.session_state.current_page = 'images'
        
        with col4:
            # Right-aligned logout button
            col_spacer, col_logout = st.columns([3, 1])
            with col_logout:
                if st.button("🚪 Logout"):
                    self.logout_user()
        
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown("---")
        
        # Render Current Page
        if st.session_state.current_page == 'csv':
            self.render_csv_analytics_page()
        elif st.session_state.current_page == 'documents':
            self.render_documents_page()
        elif st.session_state.current_page == 'images':
            self.render_images_page()

    def render_csv_analytics_page(self):
        st.markdown("## 📊 CSV Analytics")
        
        # Upload Section
        st.markdown("### 📤 Upload Dataset")
        uploaded_file = st.file_uploader(
            "Choose CSV file for analysis",
            type="csv",
            help="Upload your dataset for AI-powered analysis"
        )
        
        if uploaded_file:
            try:
                df = pd.read_csv(uploaded_file)
                st.session_state.csv_data = df
                st.session_state.csv_file_name = uploaded_file.name
                
                # Create database
                self.create_csv_database(df)
                
                st.success(f"✅ Dataset loaded: {uploaded_file.name}")
                
                # Dataset metrics
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-value">{len(df):,}</div>
                        <div class="metric-label">Rows</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col2:
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-value">{len(df.columns)}</div>
                        <div class="metric-label">Columns</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col3:
                    memory_mb = df.memory_usage(deep=True).sum() / 1024 / 1024
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-value">{memory_mb:.1f} MB</div>
                        <div class="metric-label">Memory</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col4:
                    missing = df.isnull().sum().sum()
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-value">{missing:,}</div>
                        <div class="metric-label">Missing Values</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Data Preview
                st.markdown("### 📋 Data Preview")
                tab1, tab2, tab3 = st.tabs(["📊 Sample Data", "📈 Statistics", "🔍 Info"])
                
                with tab1:
                    st.dataframe(df.head(10))
                
                with tab2:
                    st.dataframe(df.describe())
                
                with tab3:
                    info_df = pd.DataFrame({
                        'Column': df.columns,
                        'Type': df.dtypes,
                        'Non-Null': df.count(),
                        'Null %': (df.isnull().sum() / len(df) * 100).round(2)
                    })
                    st.dataframe(info_df)
                
            except Exception as e:
                st.error(f"Error loading CSV: {str(e)}")
        
        # Query Interface
        if st.session_state.csv_data is not None:
            st.markdown("### 🤖 Natural Language Queries")
            
            with st.expander("💡 Example Questions"):
                st.markdown("""
                **Data Exploration:**
                - "Show me the top 10 records"
                - "What are the column names and data types?"
                - "How many missing values are there?"
                
                **Analysis:**
                - "What is the average salary by department?"
                - "Show correlation between age and income"
                - "Group by category and count records"
                """)
            
            query = st.text_input("🔍 Ask a question about your data:", placeholder="e.g., What is the average revenue by category?")
            
            if st.button("🚀 Analyze Data") and query:
                if not self.models_ready:
                    st.error("❌ AI models not available. Cannot process natural language queries.")
                    st.info("💡 Please restart the application or check your Google API key.")
                    return
                
                with st.spinner("🧠 Analyzing data..."):
                    result = self.execute_csv_query(query)
                    
                    if result.get('success', False):
                        st.success("✅ Analysis complete!")
                        
                        with st.expander("🔧 Generated SQL"):
                            st.code(result['sql_query'], language='sql')
                        
                        st.markdown("### 📊 Results")
                        result_df = result['result']
                        
                        if not result_df.empty:
                            st.dataframe(result_df)
                            
                            # Auto-visualization
                            if len(result_df.columns) == 2 and len(result_df) <= 20:
                                col1, col2 = st.columns(2)
                                
                                with col1:
                                    if result_df.iloc[:, 1].dtype in ['int64', 'float64']:
                                        fig = px.bar(result_df, x=result_df.columns[0], y=result_df.columns[1])
                                        fig.update_layout(
                                            plot_bgcolor='#000000',
                                            paper_bgcolor='#000000',
                                            font_color='#ffffff'
                                        )
                                        st.plotly_chart(fig, use_container_width=True)
                                
                                with col2:
                                    if len(result_df) <= 10:
                                        fig = px.pie(result_df, values=result_df.columns[1], names=result_df.columns[0])
                                        fig.update_layout(
                                            plot_bgcolor='#000000',
                                            paper_bgcolor='#000000',
                                            font_color='#ffffff'
                                        )
                                        st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.info("Query executed successfully but returned no results.")
                    else:
                        st.error(f"Analysis failed: {result.get('error', 'Unknown error')}")

    def render_documents_page(self):
        st.markdown("## 📄 Document Intelligence")
        
        # Show AI Model Status
        if self.models_ready:
            st.success("🤖 **AI Models Ready:** Document processing is fully operational!")
        else:
            st.error("❌ **AI Models Not Available:** Document processing is currently disabled.")
            st.info("💡 Please check your Google API key and restart the application.")
            return
        
        # Upload Section
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📄 PDF Documents")
            uploaded_pdfs = st.file_uploader(
                "Upload PDF files",
                type="pdf",
                accept_multiple_files=True,
                key="pdf_uploader"
            )
        
        with col2:
            st.markdown("### 📝 Word Documents")
            uploaded_words = st.file_uploader(
                "Upload Word files",
                type=["docx", "doc"],
                accept_multiple_files=True,
                key="word_uploader"
            )
        
        if uploaded_pdfs or uploaded_words:
            if st.button("🔄 Process Documents"):
                with st.spinner("📄 Processing documents..."):
                    all_text = ""
                    processed_files = []
                    
                    try:
                        # Process PDFs
                        if uploaded_pdfs:
                            pdf_text, pdf_files = self.extract_pdf_text(uploaded_pdfs)
                            if pdf_text.strip():
                                all_text += pdf_text
                                processed_files.extend(pdf_files)
                                st.info(f"📄 Processed PDFs: {', '.join([f.replace('📄 ', '') for f in pdf_files])}")
                        
                        # Process Word documents
                        if uploaded_words:
                            word_text, word_files = self.extract_word_text(uploaded_words)
                            if word_text.strip():
                                all_text += word_text
                                processed_files.extend(word_files)
                                st.info(f"📝 Processed Word docs: {', '.join([f.replace('📝 ', '') for f in word_files])}")
                        
                        if all_text.strip():
                            # Create text chunks
                            with st.spinner("🔧 Creating text chunks..."):
                                text_chunks = self.create_text_chunks(all_text)
                                st.info(f"📋 Created {len(text_chunks)} text chunks")
                            
                            # Create vector store
                            if text_chunks:
                                with st.spinner("🧠 Building AI knowledge base..."):
                                    success, message = self.create_vector_store(text_chunks)
                                    if success:
                                        st.session_state.processed_files = processed_files
                                        st.success(f"✅ **Document Processing Complete!** {message}")
                                        st.balloons()
                                    else:
                                        st.error(f"❌ Vector store creation failed: {message}")
                            else:
                                st.warning("⚠️ No text chunks created from documents.")
                        else:
                            st.warning("⚠️ No text content found in the uploaded documents.")
                            
                    except Exception as e:
                        st.error(f"❌ Error processing documents: {str(e)}")
        
        # Document Q&A Interface
        if st.session_state.document_vector_store is not None:
            st.markdown("---")
            st.markdown("### 🤖 Document Question & Answer")
            
            # Show processed files status
            if st.session_state.processed_files:
                st.success(f"📁 **Active Documents:** {', '.join([f.split(' ', 1)[1] if ' ' in f else f for f in st.session_state.processed_files])}")
            
            # Example questions
            with st.expander("💡 Example Questions You Can Ask"):
                st.markdown("""
                **Document Analysis:**
                - "What are the main topics discussed in these documents?"
                - "Can you summarize the key findings?"
                - "What are the important dates mentioned?"
                - "List all the recommendations provided"
                - "What are the conclusions?"
                - "Extract all numerical data mentioned"
                - "Who are the key people mentioned?"
                - "What are the main challenges discussed?"
                """)
            
            # Question input
            question = st.text_area(
                "💬 Ask any question about your documents:", 
                placeholder="What are the main points discussed in the documents?",
                height=100
            )
            
            if st.button("🔍 Get Answer from Documents", type="primary") and question.strip():
                with st.spinner("🔍 Searching through your documents..."):
                    try:
                        response = self.query_documents(question)
                        
                        if response and not response.startswith("Error"):
                            st.markdown("### 💬 AI Response")
                            st.markdown("---")
                            st.markdown(response)
                            st.markdown("---")
                            st.info("💡 **Tip:** You can ask follow-up questions about the same documents!")
                        else:
                            st.error(f"❌ Could not process your question: {response}")
                            
                    except Exception as e:
                        st.error(f"❌ Error processing question: {str(e)}")
            
            # Clear documents option
            st.markdown("---")
            if st.button("🗑️ Clear All Documents", help="Remove all processed documents"):
                st.session_state.document_vector_store = None
                st.session_state.processed_files = []
                st.success("✅ All documents cleared!")
                st.rerun()

    def render_images_page(self):
        st.markdown("## 🖼️ Image Intelligence")
        
        # Show AI Model Status
        if self.models_ready:
            st.success("🤖 **AI Models Ready:** Image analysis is fully operational!")
        else:
            st.error("❌ **AI Models Not Available:** Image analysis is currently disabled.")
            st.info("💡 Please check your Google API key and restart the application.")
            return
        
        # Upload Section
        uploaded_image = st.file_uploader(
            "Upload an image for AI analysis",
            type=["jpg", "jpeg", "png", "gif", "bmp", "webp"]
        )
        
        if uploaded_image:
            if st.button("🔄 Process Image"):
                with st.spinner("🖼️ Processing image..."):
                    success, message = self.process_image(uploaded_image)
                    if success:
                        st.success(message)
                    else:
                        st.error(message)
        
        # Image Display and Analysis
        if st.session_state.current_image is not None:
            col1, col2 = st.columns([1, 1])
            
            with col1:
                st.markdown("### 🖼️ Uploaded Image")
                st.image(st.session_state.current_image)
            
            with col2:
                st.markdown("### 🔍 Quick Actions")
                
                if st.button("📝 Extract Text (OCR)", type="primary"):
                    with st.spinner("🔍 Extracting text from image..."):
                        response = self.analyze_image("Extract all text visible in this image. Be very detailed and accurate. Include any numbers, signs, labels, or written content you can see.")
                        if response and not response.startswith("Error"):
                            st.markdown("### 📝 Extracted Text")
                            st.markdown(response)
                        else:
                            st.error(f"OCR failed: {response}")
                
                if st.button("🔍 Comprehensive Analysis", type="secondary"):
                    with st.spinner("🧠 Analyzing image comprehensively..."):
                        response = self.analyze_image("Provide a detailed analysis of this image. Describe everything you see including objects, people, activities, colors, composition, setting, mood, and any text or symbols.")
                        if response and not response.startswith("Error"):
                            st.markdown("### 🔍 Image Analysis")
                            st.markdown(response)
                        else:
                            st.error(f"Analysis failed: {response}")
            
            # Custom Question Section
            st.markdown("---")
            st.markdown("### 💬 Ask About This Image")
            
            with st.expander("💡 Example Questions You Can Ask"):
                st.markdown("""
                **Visual Analysis:**
                - "What objects can you identify in this image?"
                - "Describe the people in the image"
                - "What is happening in this scene?"
                - "What colors are most prominent?"
                - "Describe the composition and layout"
                - "What is the mood or atmosphere of this image?"
                - "Are there any text, signs, or symbols visible?"
                - "What time of day does this appear to be?"
                - "What can you tell me about the location or setting?"
                """)
            
            image_question = st.text_area(
                "🔍 Ask a specific question about the image:",
                placeholder="e.g., What brand logos can you see in this image?",
                height=80
            )
            
            if st.button("🚀 Analyze Question", type="primary") and image_question.strip():
                with st.spinner("🧠 Analyzing your question..."):
                    response = self.analyze_image(image_question)
                    if response and not response.startswith("Error"):
                        st.markdown("### 💬 AI Response")
                        st.markdown("---")
                        st.markdown(response)
                        st.markdown("---")
                    else:
                        st.error(f"Analysis failed: {response}")

    # Supporting Methods
    def create_csv_database(self, df):
        try:
            connection = sqlite3.connect(f"{st.session_state.db_name}.db")
            df.to_sql(st.session_state.table_name, connection, if_exists='replace', index=False)
            connection.close()
            return True
        except Exception as e:
            st.error(f"Database error: {str(e)}")
            return False

    def generate_sql_query(self, question, df):
        if not self.models_ready:
            return "SELECT * FROM data_table LIMIT 10;"
        
        columns = list(df.columns)
        sample_data = df.head(3).to_string()
        
        prompt = f"""
        Generate a SQL query to answer: {question}
        
        Table: {st.session_state.table_name}
        Columns: {', '.join(columns)}
        Sample data: {sample_data}
        
        Return only the SQL query, no explanations or formatting.
        """
        
        try:
            response = self.gemini_model.invoke(prompt)
            sql_query = response.content.strip()
            sql_query = sql_query.replace('``````', '').replace('``````', '').strip()
            return sql_query
        except Exception as e:
            st.error(f"Error generating SQL: {str(e)}")
            return f"SELECT * FROM {st.session_state.table_name} LIMIT 10;"

    def execute_csv_query(self, question):
        if st.session_state.csv_data is None:
            return {"success": False, "error": "No CSV data loaded"}
        
        try:
            df = st.session_state.csv_data
            sql_query = self.generate_sql_query(question, df)
            
            connection = sqlite3.connect(f"{st.session_state.db_name}.db")
            result_df = pd.read_sql_query(sql_query, connection)
            connection.close()
            
            self.auth_manager.update_user_stats(st.session_state.username, "csv_queries")
            
            return {
                'sql_query': sql_query,
                'result': result_df,
                'success': True
            }
        except Exception as e:
            return {'error': str(e), 'success': False}

    def analyze_image(self, question=""):
        if not self.models_ready:
            return "Error: AI models not available for image analysis."
        
        if st.session_state.current_image is None:
            return "Error: No image uploaded."
        
        try:
            prompt = f"Analyze this image and answer: {question}" if question else "Provide a comprehensive analysis of this image."
            response = self.gemini_vision.generate_content([prompt, st.session_state.current_image])
            self.auth_manager.update_user_stats(st.session_state.username, "image_queries")
            return response.text
        except Exception as e:
            return f"Error analyzing image: {str(e)}"

    def query_documents(self, question):
        if not self.models_ready:
            return "Error: AI models not available for document analysis."
        
        if st.session_state.document_vector_store is None:
            return "Error: No documents have been processed yet."
        
        try:
            # Perform similarity search
            docs = st.session_state.document_vector_store.similarity_search(question, k=4)
            
            if not docs:
                return "No relevant information found in the documents for your question."
            
            # Create detailed prompt for better responses
            prompt_template = """
            You are an AI assistant that answers questions based on provided document content.
            
            Use the following pieces of context to answer the question at the end. 
            If you don't know the answer from the context, say so clearly.
            Be comprehensive and detailed in your response.
            
            Context:
            {context}
            
            Question: {question}
            
            Detailed Answer:
            """
            
            prompt = PromptTemplate(template=prompt_template, input_variables=["context", "question"])
            chain = load_qa_chain(self.gemini_model, chain_type="stuff", prompt=prompt)
            
            response = chain.invoke({"input_documents": docs, "question": question}, return_only_outputs=True)
            self.auth_manager.update_user_stats(st.session_state.username, "document_queries")
            
            return response['output_text']
            
        except Exception as e:
            return f"Error processing your question: {str(e)}"

    def process_image(self, uploaded_image):
        try:
            image = Image.open(uploaded_image)
            st.session_state.current_image = image
            return True, f"✅ Image '{uploaded_image.name}' processed successfully!"
        except Exception as e:
            return False, f"Error processing image: {str(e)}"

    def extract_pdf_text(self, pdf_files):
        text = ""
        processed = []
        
        for pdf_file in pdf_files:
            try:
                pdf_reader = PdfReader(pdf_file)
                pdf_text = ""
                
                for page_num, page in enumerate(pdf_reader.pages):
                    page_text = page.extract_text()
                    if page_text.strip():
                        pdf_text += f"\n--- Page {page_num + 1} of {pdf_file.name} ---\n{page_text}\n"
                
                if pdf_text.strip():
                    text += pdf_text
                    processed.append(f"📄 {pdf_file.name}")
                else:
                    st.warning(f"⚠️ No extractable text found in {pdf_file.name}")
                    
            except Exception as e:
                st.error(f"❌ Error reading {pdf_file.name}: {str(e)}")
        
        return text, processed

    def extract_word_text(self, word_files):
        text = ""
        processed = []
        
        for word_file in word_files:
            try:
                doc = docx.Document(word_file)
                word_text = ""
                
                for paragraph in doc.paragraphs:
                    if paragraph.text.strip():
                        word_text += paragraph.text + "\n"
                
                if word_text.strip():
                    text += f"\n--- Document: {word_file.name} ---\n{word_text}\n"
                    processed.append(f"📝 {word_file.name}")
                else:
                    st.warning(f"⚠️ No text content found in {word_file.name}")
                    
            except Exception as e:
                st.error(f"❌ Error reading {word_file.name}: {str(e)}")
        
        return text, processed

    def create_text_chunks(self, text):
        if not text.strip():
            return []
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=10000,
            chunk_overlap=1000,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        chunks = text_splitter.split_text(text)
        return [chunk for chunk in chunks if chunk.strip()]

    def create_vector_store(self, text_chunks):
        if not self.models_ready:
            return False, "AI models not available for creating vector store."
        
        try:
            if not text_chunks:
                return False, "No text chunks provided for processing."
            
            # Create vector store with embeddings
            vector_store = FAISS.from_texts(text_chunks, self.embeddings)
            st.session_state.document_vector_store = vector_store
            
            return True, f"Successfully created knowledge base with {len(text_chunks)} text segments."
            
        except Exception as e:
            return False, f"Failed to create vector store: {str(e)}"

    def logout_user(self):
        # Clear all session state
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        
        st.success("🚪 Logged out successfully!")
        time.sleep(1)
        st.rerun()

    def run(self):
        if not st.session_state.authenticated:
            self.render_modern_landing_page()
        else:
            self.render_modern_dashboard()

# Run Application
if __name__ == "__main__":
    try:
        app = ModernMultiModalPlatform()
        app.run()
    except Exception as e:
        st.error(f"Application Error: {str(e)}")
        st.info("Please check your environment setup and API keys.")
