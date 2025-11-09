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

load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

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
        if st.session_state.get('authenticated', False):
            self.setup_models()
    
    def initialize_session_state(self):
        defaults = {
            'authenticated': False,
            'username': '',
            'current_page': 'home',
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
    
    def setup_models(self):
        try:
            self.gemini_model = ChatGoogleGenerativeAI(
                model="gemini-2.0-flash",
                temperature=0.3
            )
            self.gemini_vision = genai.GenerativeModel('gemini-2.0-flash')
            self.embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
        except Exception as e:
            st.error(f"Error setting up AI models: {str(e)}")

    def apply_modern_css(self):
        st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Poppins:wght@300;400;500;600;700&display=swap');
        
        :root {
            --primary-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            --secondary-gradient: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            --success-gradient: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            --bg-gradient: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
            --text-primary: #2d3748;
            --text-secondary: #4a5568;
            --bg-white: #ffffff;
            --shadow-sm: 0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06);
            --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
            --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
            --shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
        }
        
        /* Global Styles */
        .main {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            min-height: 100vh;
        }
        
        /* Hide Streamlit Elements */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        .stDeployButton {display:none;}
        
        /* Modern Header */
        .modern-header {
            background: var(--primary-gradient);
            padding: 4rem 2rem;
            border-radius: 0 0 3rem 3rem;
            text-align: center;
            margin: -1rem -1rem 3rem -1rem;
            box-shadow: var(--shadow-xl);
            position: relative;
            overflow: hidden;
        }
        
        .modern-header::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="20" cy="20" r="2" fill="rgba(255,255,255,0.1)"/><circle cx="80" cy="40" r="1.5" fill="rgba(255,255,255,0.1)"/><circle cx="40" cy="80" r="1" fill="rgba(255,255,255,0.1)"/></svg>');
            opacity: 0.3;
        }
        
        .modern-header h1 {
            color: white;
            font-size: 3.5rem;
            font-weight: 800;
            margin: 0;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
            font-family: 'Poppins', sans-serif;
            position: relative;
            z-index: 1;
        }
        
        .modern-header p {
            color: rgba(255,255,255,0.9);
            font-size: 1.3rem;
            margin: 1rem 0 0 0;
            font-weight: 400;
            position: relative;
            z-index: 1;
        }
        
        /* Authentication Container */
        .auth-container {
            max-width: 450px;
            margin: 2rem auto;
            background: var(--bg-white);
            border-radius: 2rem;
            box-shadow: var(--shadow-xl);
            overflow: hidden;
            border: 1px solid rgba(255,255,255,0.8);
        }
        
        .auth-header {
            background: var(--secondary-gradient);
            padding: 2rem;
            text-align: center;
            color: white;
        }
        
        .auth-header h2 {
            margin: 0;
            font-size: 1.8rem;
            font-weight: 600;
        }
        
        .auth-form {
            padding: 2.5rem;
        }
        
        /* Modern Sidebar */
        .modern-sidebar {
            background: var(--bg-white);
            border-radius: 1.5rem;
            margin: 1rem;
            padding: 1.5rem;
            box-shadow: var(--shadow-lg);
            border: 1px solid rgba(0,0,0,0.05);
        }
        
        .sidebar-nav {
            list-style: none;
            padding: 0;
            margin: 0;
        }
        
        .sidebar-nav-item {
            margin: 0.5rem 0;
        }
        
        .sidebar-nav-link {
            display: block;
            padding: 1rem 1.5rem;
            color: var(--text-primary);
            text-decoration: none;
            border-radius: 1rem;
            transition: all 0.3s ease;
            font-weight: 500;
            font-size: 0.95rem;
        }
        
        .sidebar-nav-link:hover {
            background: var(--primary-gradient);
            color: white;
            transform: translateY(-2px);
            box-shadow: var(--shadow-md);
        }
        
        .sidebar-nav-link.active {
            background: var(--primary-gradient);
            color: white;
            box-shadow: var(--shadow-md);
        }
        
        /* Modern Cards */
        .modern-card {
            background: var(--bg-white);
            border-radius: 1.5rem;
            padding: 2rem;
            margin: 1rem 0;
            box-shadow: var(--shadow-lg);
            border: 1px solid rgba(0,0,0,0.05);
            transition: all 0.3s ease;
        }
        
        .modern-card:hover {
            transform: translateY(-5px);
            box-shadow: var(--shadow-xl);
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
            background: var(--primary-gradient);
            display: flex;
            align-items: center;
            justify-content: center;
            margin-right: 1rem;
            font-size: 1.5rem;
            color: white;
        }
        
        .card-title {
            font-size: 1.5rem;
            font-weight: 600;
            color: var(--text-primary);
            margin: 0;
        }
        
        .card-description {
            color: var(--text-secondary);
            line-height: 1.6;
            font-size: 1rem;
        }
        
        /* Modern Buttons */
        .stButton > button {
            background: var(--primary-gradient);
            color: white;
            border: none;
            border-radius: 1rem;
            padding: 0.75rem 2rem;
            font-weight: 600;
            font-size: 1rem;
            transition: all 0.3s ease;
            box-shadow: var(--shadow-md);
        }
        
        .stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: var(--shadow-lg);
        }
        
        /* Form Styling */
        .stTextInput > div > div > input {
            border-radius: 1rem;
            border: 2px solid #e2e8f0;
            padding: 1rem;
            font-size: 1rem;
            transition: all 0.3s ease;
        }
        
        .stTextInput > div > div > input:focus {
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
        
        /* File Uploader */
        .stFileUploader > div {
            border-radius: 1rem;
            border: 2px dashed #e2e8f0;
            padding: 2rem;
            text-align: center;
            transition: all 0.3s ease;
        }
        
        .stFileUploader > div:hover {
            border-color: #667eea;
            background: rgba(102, 126, 234, 0.05);
        }
        
        /* Metrics */
        .metric-container {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin: 2rem 0;
        }
        
        .metric-card {
            background: var(--bg-white);
            border-radius: 1rem;
            padding: 1.5rem;
            text-align: center;
            box-shadow: var(--shadow-md);
            border: 1px solid rgba(0,0,0,0.05);
        }
        
        .metric-value {
            font-size: 2rem;
            font-weight: 700;
            color: var(--text-primary);
            margin: 0;
        }
        
        .metric-label {
            color: var(--text-secondary);
            font-size: 0.9rem;
            margin: 0.5rem 0 0 0;
            font-weight: 500;
        }
        
        /* Chat Interface */
        .chat-container {
            background: var(--bg-white);
            border-radius: 1.5rem;
            padding: 1.5rem;
            margin: 1rem 0;
            box-shadow: var(--shadow-lg);
            min-height: 500px;
            border: 1px solid rgba(0,0,0,0.05);
        }
        
        /* Data Table */
        .stDataFrame {
            border-radius: 1rem;
            overflow: hidden;
            box-shadow: var(--shadow-md);
        }
        
        /* Success Messages */
        .stSuccess {
            background: var(--success-gradient);
            color: white;
            border-radius: 1rem;
            border: none;
        }
        
        /* Footer */
        .modern-footer {
            text-align: center;
            padding: 3rem 2rem;
            color: var(--text-secondary);
            background: var(--bg-white);
            border-radius: 3rem 3rem 0 0;
            margin: 3rem -1rem -1rem -1rem;
            box-shadow: var(--shadow-lg);
        }
        
        /* Loading Spinner */
        .stSpinner > div {
            border-color: #667eea !important;
        }
        
        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.5rem;
            background: transparent;
        }
        
        .stTabs [data-baseweb="tab"] {
            background: var(--bg-white);
            border-radius: 1rem;
            padding: 1rem 2rem;
            font-weight: 600;
            border: 2px solid transparent;
            transition: all 0.3s ease;
        }
        
        .stTabs [aria-selected="true"] {
            background: var(--primary-gradient);
            color: white;
            box-shadow: var(--shadow-md);
        }
        
        /* Responsive Design */
        @media (max-width: 768px) {
            .modern-header h1 {
                font-size: 2.5rem;
            }
            
            .modern-header p {
                font-size: 1.1rem;
            }
            
            .modern-card {
                padding: 1.5rem;
            }
        }
        </style>
        """, unsafe_allow_html=True)

    def render_modern_landing_page(self):
        st.set_page_config(
            page_title="Elite MultiModal AI Platform",
            page_icon="🚀",
            layout="wide",
            initial_sidebar_state="collapsed"
        )
        
        self.apply_modern_css()
        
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
        
        col1, col2, col3, col4 = st.columns(4)
        
        features = [
            ("📊", "CSV Analytics", "Intelligent data analysis with natural language queries and auto-generated visualizations"),
            ("📄", "Document Intelligence", "Advanced PDF and Word processing with semantic search and Q&A capabilities"),
            ("🖼️", "Vision AI", "State-of-the-art image analysis, OCR, and visual understanding powered by Gemini"),
            ("🔒", "Enterprise Security", "Secure multi-user authentication with encrypted data and session management")
        ]
        
        for i, (icon, title, desc) in enumerate(features):
            with [col1, col2, col3, col4][i]:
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
        st.markdown('<div class="auth-header"><h2>Welcome Back</h2></div>', unsafe_allow_html=True)
        st.markdown('<div class="auth-form">', unsafe_allow_html=True)
        
        with st.form("modern_login_form", clear_on_submit=False):
            username = st.text_input("👤 Username", placeholder="Enter your username")
            password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
            
            submitted = st.form_submit_button("🚀 Sign In", use_container_width=True)
            
            if submitted:
                if username and password:
                    success, message = self.auth_manager.login_user(username, password)
                    if success:
                        st.session_state.authenticated = True
                        st.session_state.username = username
                        st.success(message)
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Please fill in all fields!")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    def render_modern_register_form(self):
        st.markdown('<div class="auth-header"><h2>Join Elite Platform</h2></div>', unsafe_allow_html=True)
        st.markdown('<div class="auth-form">', unsafe_allow_html=True)
        
        with st.form("modern_register_form", clear_on_submit=False):
            full_name = st.text_input("👤 Full Name", placeholder="Enter your full name")
            username = st.text_input("🧑‍💼 Username", placeholder="Choose a username")
            email = st.text_input("📧 Email", placeholder="Enter your email address")
            password = st.text_input("🔒 Password", type="password", placeholder="Create a password")
            confirm_password = st.text_input("🔐 Confirm Password", type="password", placeholder="Confirm your password")
            
            submitted = st.form_submit_button("✨ Create Account", use_container_width=True)
            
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
        st.set_page_config(
            page_title="Elite AI Dashboard",
            page_icon="🚀",
            layout="wide"
        )
        
        self.apply_modern_css()
        
        # Dashboard Header
        user_info = self.auth_manager.get_user_info(st.session_state.username)
        
        st.markdown(f"""
        <div class="modern-header">
            <h1>👋 Welcome, {user_info.get('full_name', st.session_state.username)}</h1>
            <p>Elite MultiModal AI Dashboard • Advanced Analytics & Intelligence</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Top Navigation
        col1, col2, col3, col4, col5 = st.columns([1, 1, 1, 1, 1])
        
        with col1:
            if st.button("🏠 Home", use_container_width=True):
                st.session_state.current_page = 'home'
        
        with col2:
            if st.button("📊 CSV Analytics", use_container_width=True):
                st.session_state.current_page = 'csv'
        
        with col3:
            if st.button("📄 Documents", use_container_width=True):
                st.session_state.current_page = 'documents'
        
        with col4:
            if st.button("🖼️ Images", use_container_width=True):
                st.session_state.current_page = 'images'
        
        with col5:
            if st.button("🚪 Logout", use_container_width=True):
                self.logout_user()
        
        st.markdown("---")
        
        # Render Current Page
        if st.session_state.current_page == 'home':
            self.render_home_page()
        elif st.session_state.current_page == 'csv':
            self.render_csv_analytics_page()
        elif st.session_state.current_page == 'documents':
            self.render_documents_page()
        elif st.session_state.current_page == 'images':
            self.render_images_page()

    def render_home_page(self):
        st.markdown("## 🏠 Dashboard Overview")
        
        # User Statistics
        user_info = self.auth_manager.get_user_info(st.session_state.username)
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{user_info.get('login_count', 0)}</div>
                <div class="metric-label">Total Logins</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{user_info.get('csv_queries', 0)}</div>
                <div class="metric-label">CSV Queries</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{user_info.get('document_queries', 0)}</div>
                <div class="metric-label">Document Queries</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{user_info.get('image_queries', 0)}</div>
                <div class="metric-label">Image Analyses</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Chat Interface
        st.markdown("## 💬 AI Assistant")
        
        st.markdown('<div class="chat-container">', unsafe_allow_html=True)
        
        # Display chat history
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        # Chat input
        if prompt := st.chat_input("Ask me anything about your data..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            
            with st.chat_message("user"):
                st.markdown(prompt)
            
            with st.chat_message("assistant"):
                with st.spinner("🧠 AI is thinking..."):
                    response = self.process_query(prompt)
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
        
        st.markdown('</div>', unsafe_allow_html=True)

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
                    st.dataframe(df.head(10), use_container_width=True)
                
                with tab2:
                    st.dataframe(df.describe(), use_container_width=True)
                
                with tab3:
                    info_df = pd.DataFrame({
                        'Column': df.columns,
                        'Type': df.dtypes,
                        'Non-Null': df.count(),
                        'Null %': (df.isnull().sum() / len(df) * 100).round(2)
                    })
                    st.dataframe(info_df, use_container_width=True)
                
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
            
            if st.button("🚀 Analyze Data", use_container_width=True) and query:
                with st.spinner("🧠 Analyzing data..."):
                    result = self.execute_csv_query(query)
                    
                    if result.get('success', False):
                        st.success("✅ Analysis complete!")
                        
                        with st.expander("🔧 Generated SQL"):
                            st.code(result['sql_query'], language='sql')
                        
                        st.markdown("### 📊 Results")
                        result_df = result['result']
                        
                        if not result_df.empty:
                            st.dataframe(result_df, use_container_width=True)
                            
                            # Auto-visualization
                            if len(result_df.columns) == 2 and len(result_df) <= 20:
                                col1, col2 = st.columns(2)
                                
                                with col1:
                                    if result_df.iloc[:, 1].dtype in ['int64', 'float64']:
                                        fig = px.bar(result_df, x=result_df.columns[0], y=result_df.columns[1])
                                        st.plotly_chart(fig, use_container_width=True)
                                
                                with col2:
                                    if len(result_df) <= 10:
                                        fig = px.pie(result_df, values=result_df.columns[1], names=result_df.columns[0])
                                        st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.info("Query executed successfully but returned no results.")
                    else:
                        st.error(f"Analysis failed: {result.get('error', 'Unknown error')}")

    def render_documents_page(self):
        st.markdown("## 📄 Document Intelligence")
        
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
            if st.button("🔄 Process Documents", use_container_width=True):
                with st.spinner("Processing documents..."):
                    all_text = ""
                    processed_files = []
                    
                    if uploaded_pdfs:
                        pdf_text, pdf_files = self.extract_pdf_text(uploaded_pdfs)
                        all_text += pdf_text
                        processed_files.extend(pdf_files)
                    
                    if uploaded_words:
                        word_text, word_files = self.extract_word_text(uploaded_words)
                        all_text += word_text
                        processed_files.extend(word_files)
                    
                    if all_text.strip():
                        text_chunks = self.create_text_chunks(all_text)
                        if text_chunks:
                            success, message = self.create_vector_store(text_chunks)
                            if success:
                                st.session_state.processed_files = processed_files
                                st.success(message)
                            else:
                                st.error(message)
        
        # Document Q&A
        if st.session_state.document_vector_store is not None:
            st.markdown("### 🤖 Ask Questions About Your Documents")
            
            question = st.text_input("💬 Ask about your documents:", placeholder="What are the main points discussed?")
            
            if st.button("🔍 Search Documents", use_container_width=True) and question:
                with st.spinner("Searching documents..."):
                    response = self.query_documents(question)
                    st.markdown(response)

    def render_images_page(self):
        st.markdown("## 🖼️ Image Intelligence")
        
        # Upload Section
        uploaded_image = st.file_uploader(
            "Upload an image for AI analysis",
            type=["jpg", "jpeg", "png", "gif", "bmp", "webp"]
        )
        
        if uploaded_image:
            if st.button("🔄 Process Image", use_container_width=True):
                with st.spinner("Processing image..."):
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
                st.image(st.session_state.current_image, use_container_width=True)
            
            with col2:
                st.markdown("### 🔍 Quick Actions")
                
                if st.button("📝 Extract Text (OCR)", use_container_width=True):
                    with st.spinner("Extracting text..."):
                        response = self.analyze_image("Extract all text visible in this image")
                        st.markdown(response)
                
                if st.button("🔍 Analyze Image", use_container_width=True):
                    with st.spinner("Analyzing image..."):
                        response = self.analyze_image()
                        st.markdown(response)
            
            # Custom Question
            st.markdown("### 💬 Ask About This Image")
            image_question = st.text_input("🔍 Ask a specific question about the image:")
            
            if st.button("🚀 Analyze", use_container_width=True) and image_question:
                with st.spinner("Analyzing..."):
                    response = self.analyze_image(image_question)
                    st.markdown(response)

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
        columns = list(df.columns)
        sample_data = df.head(3).to_string()
        
        prompt = f"""
        Generate a SQL query to answer: {question}
        
        Table: {st.session_state.table_name}
        Columns: {', '.join(columns)}
        Sample data: {sample_data}
        
        Return only the SQL query, no explanations.
        """
        
        try:
            response = self.gemini_model.invoke(prompt)
            return response.content.strip().replace('``````', '').strip()
        except Exception as e:
            return f"Error: {str(e)}"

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

    def process_query(self, question):
        responses = []
        
        if st.session_state.csv_data is not None and any(word in question.lower() for word in ['data', 'csv', 'table', 'average', 'sum', 'count']):
            result = self.execute_csv_query(question)
            if result.get('success'):
                responses.append(f"📊 **CSV Analysis:** {result['result'].to_string()}")
        
        if st.session_state.current_image is not None and any(word in question.lower() for word in ['image', 'picture', 'see']):
            responses.append(self.analyze_image(question))
        
        if st.session_state.document_vector_store is not None and any(word in question.lower() for word in ['document', 'pdf', 'text']):
            responses.append(self.query_documents(question))
        
        return "\n\n".join(responses) if responses else "Please upload some data first!"

    def analyze_image(self, question=""):
        if st.session_state.current_image is None:
            return "No image uploaded."
        
        try:
            prompt = f"Analyze this image and answer: {question}" if question else "Provide a comprehensive analysis of this image."
            response = self.gemini_vision.generate_content([prompt, st.session_state.current_image])
            self.auth_manager.update_user_stats(st.session_state.username, "image_queries")
            return f"🖼️ **Image Analysis:** {response.text}"
        except Exception as e:
            return f"Error: {str(e)}"

    def query_documents(self, question):
        if st.session_state.document_vector_store is None:
            return "No documents processed."
        
        try:
            docs = st.session_state.document_vector_store.similarity_search(question, k=4)
            
            prompt_template = """
            Answer based on context: {context}
            Question: {question}
            """
            
            prompt = PromptTemplate(template=prompt_template, input_variables=["context", "question"])
            chain = load_qa_chain(self.gemini_model, chain_type="stuff", prompt=prompt)
            
            response = chain.invoke({"input_documents": docs, "question": question}, return_only_outputs=True)
            self.auth_manager.update_user_stats(st.session_state.username, "document_queries")
            
            return f"📄 **Document Analysis:** {response['output_text']}"
        except Exception as e:
            return f"Error: {str(e)}"

    def process_image(self, uploaded_image):
        try:
            image = Image.open(uploaded_image)
            st.session_state.current_image = image
            return True, "Image processed successfully!"
        except Exception as e:
            return False, f"Error: {str(e)}"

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
                        pdf_text += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
                
                if pdf_text.strip():
                    text += pdf_text
                    processed.append(f"📄 {pdf_file.name}")
            except Exception as e:
                st.error(f"Error reading {pdf_file.name}: {str(e)}")
        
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
                    text += f"\n--- {word_file.name} ---\n{word_text}\n"
                    processed.append(f"📝 {word_file.name}")
            except Exception as e:
                st.error(f"Error reading {word_file.name}: {str(e)}")
        
        return text, processed

    def create_text_chunks(self, text):
        if not text.strip():
            return []
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=10000,
            chunk_overlap=1000,
            length_function=len
        )
        
        return text_splitter.split_text(text)

    def create_vector_store(self, text_chunks):
        try:
            if not text_chunks:
                return False, "No text chunks to process"
            
            vector_store = FAISS.from_texts(text_chunks, self.embeddings)
            st.session_state.document_vector_store = vector_store
            return True, f"Created vector store with {len(text_chunks)} chunks"
        except Exception as e:
            return False, f"Error: {str(e)}"

    def logout_user(self):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.success("Logged out successfully!")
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
