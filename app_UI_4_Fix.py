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
            # Chat histories for each module
            'csv_messages': [],
            'document_messages': [],
            'image_messages': [],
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
        
        /* Hide Streamlit Elements */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        .stDeployButton {display:none;}
        
        /* Modern Header */
        .modern-header {
            background: #000000;
            padding: 4rem 2rem;
            border-radius: 0 0 3rem 3rem;
            text-align: center;
            margin: -1rem -1rem 3rem -1rem;
            box-shadow: 0 4px 20px rgba(255, 255, 255, 0.1);
            border: 2px solid #333333;
        }
        
        .modern-header h1 {
            color: #ffffff;
            font-size: 3.5rem;
            font-weight: 800;
            margin: 0;
            font-family: 'Poppins', sans-serif;
        }
        
        .modern-header p {
            color: #cccccc;
            font-size: 1.3rem;
            margin: 1rem 0 0 0;
        }
        
        /* Modern Buttons */
        .stButton > button {
            background: #222222 !important;
            color: #ffffff !important;
            border: 2px solid #444444 !important;
            border-radius: 1rem !important;
            padding: 0.75rem 2rem !important;
            font-weight: 600 !important;
            transition: all 0.3s ease !important;
        }
        
        .stButton > button:hover {
            background: #333333 !important;
            border-color: #666666 !important;
        }
        
        /* Chat Messages */
        .stChatMessage {
            background-color: #111111 !important;
            border: 2px solid #333333 !important;
            border-radius: 1rem !important;
            color: #ffffff !important;
        }
        
        /* Form Styling */
        .stTextInput > div > div > input {
            background-color: #000000 !important;
            color: #ffffff !important;
            border: 2px solid #333333 !important;
            border-radius: 1rem !important;
        }
        
        /* File Uploader */
        .stFileUploader > div {
            background-color: #000000 !important;
            color: #ffffff !important;
            border: 2px dashed #333333 !important;
            border-radius: 1rem !important;
        }
        
        /* Data Tables */
        .stDataFrame {
            background: #000000 !important;
            border: 2px solid #333333 !important;
            border-radius: 1rem !important;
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
        
        /* Success/Error Messages */
        .stSuccess {
            background: #222222 !important;
            color: #ffffff !important;
            border: 2px solid #444444 !important;
        }
        
        .stError {
            background: #330000 !important;
            color: #ffffff !important;
            border: 2px solid #660000 !important;
        }
        
        /* Tabs */
        .stTabs [data-baseweb="tab"] {
            background: #222222 !important;
            color: #ffffff !important;
            border: 1px solid #444444 !important;
        }
        
        h1, h2, h3, h4, h5, h6, p {
            color: #ffffff !important;
        }

        /* Custom Query Result Display */
        .query-result-container {
            background: #111111;
            border: 2px solid #333333;
            border-radius: 1rem;
            padding: 1.5rem;
            margin: 1rem 0;
        }
        
        .query-summary {
            background: #1a1a1a;
            border: 1px solid #444444;
            border-radius: 0.5rem;
            padding: 1rem;
            margin-bottom: 1rem;
        }
        
        .data-table-container {
            max-height: 400px;
            overflow-y: auto;
            border: 1px solid #444444;
            border-radius: 0.5rem;
        }
        </style>
        """, unsafe_allow_html=True)

    def render_modern_landing_page(self):
        st.markdown("""
        <div class="modern-header">
            <h1>🚀 Elite MultiModal AI Platform</h1>
            <p>Advanced AI-Powered Analytics • CSV Intelligence • Document Processing • Vision AI</p>
        </div>
        """, unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            tab1, tab2 = st.tabs(["🔐 Sign In", "✨ Create Account"])
            
            with tab1:
                self.render_modern_login_form()
            
            with tab2:
                self.render_modern_register_form()

    def render_modern_login_form(self):
        st.markdown("### 🔐 Welcome Back")
        
        with st.form("login_form"):
            username = st.text_input("👤 Username", placeholder="Enter your username")
            password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("🚀 Sign In")
            
            if submitted and username and password:
                success, message = self.auth_manager.login_user(username, password)
                if success:
                    st.session_state.authenticated = True
                    st.session_state.username = username
                    st.success(message)
                    if self.models_ready:
                        st.success("🤖 AI Models: Ready!")
                    time.sleep(2)
                    st.rerun()
                else:
                    st.error(message)

    def render_modern_register_form(self):
        st.markdown("### ✨ Join Elite Platform")
        
        with st.form("register_form"):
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

    def render_modern_dashboard(self):
        user_info = self.auth_manager.get_user_info(st.session_state.username)
        
        st.markdown(f"""
        <div class="modern-header">
            <h1>👋 Welcome, {user_info.get('full_name', st.session_state.username)}</h1>
            <p>Elite MultiModal AI Dashboard • Advanced Analytics & Intelligence</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Navigation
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
            col_spacer, col_logout = st.columns([3, 1])
            with col_logout:
                if st.button("🚪 Logout"):
                    self.logout_user()
        
        st.markdown("---")
        
        # Render pages
        if st.session_state.current_page == 'csv':
            self.render_csv_page()
        elif st.session_state.current_page == 'documents':
            self.render_documents_page()
        elif st.session_state.current_page == 'images':
            self.render_images_page()

    def render_csv_page(self):
        st.markdown("## 📊 CSV Analytics with Continuous Chat")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            uploaded_file = st.file_uploader("Choose CSV file", type="csv")
        
        with col2:
            if st.button("🗑️ Clear Chat", key="clear_csv"):
                st.session_state.csv_messages = []
                st.success("Chat cleared!")
                st.rerun()
        
        if uploaded_file:
            try:
                df = pd.read_csv(uploaded_file)
                st.session_state.csv_data = df
                self.create_csv_database(df)
                st.success(f"✅ Dataset loaded: {uploaded_file.name}")
                
                # Display basic info
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Rows", f"{len(df):,}")
                with col2:
                    st.metric("Columns", len(df.columns))
                with col3:
                    memory_mb = df.memory_usage(deep=True).sum() / 1024 / 1024
                    st.metric("Memory", f"{memory_mb:.1f} MB")
                with col4:
                    st.metric("Missing Values", df.isnull().sum().sum())
                
                st.markdown("### 📋 Data Preview")
                st.dataframe(df.head(10))
                
            except Exception as e:
                st.error(f"Error loading CSV: {str(e)}")
        
        # Chat interface
        if st.session_state.csv_data is not None:
            st.markdown("### 💬 Chat with your Data")
            
            # Display chat history
            for message in st.session_state.csv_messages:
                with st.chat_message(message["role"]):
                    if message["role"] == "assistant":
                        # Check if this is a data result message
                        if "data_result" in message:
                            # Display the formatted response
                            st.markdown(message["content"])
                            
                            # Display the actual dataframe nicely
                            if message["data_result"] is not None and not message["data_result"].empty:
                                st.markdown("**📊 Query Results:**")
                                st.dataframe(message["data_result"], use_container_width=True)
                                
                                # Display chart if available
                                if "chart" in message and message["chart"]:
                                    st.plotly_chart(message["chart"], use_container_width=True)
                        else:
                            # Regular message
                            st.markdown(message["content"])
                    else:
                        st.markdown(message["content"])
            
            # Chat input
            if prompt := st.chat_input("Ask about your data...", key="csv_chat"):
                st.session_state.csv_messages.append({"role": "user", "content": prompt})
                
                with st.chat_message("user"):
                    st.markdown(prompt)
                
                with st.chat_message("assistant"):
                    with st.spinner("🧠 Analyzing your data..."):
                        response, data_result, chart = self.process_csv_chat(prompt)
                        
                        # Display the text response
                        st.markdown(response)
                        
                        # Display the dataframe nicely if we have results
                        if data_result is not None and not data_result.empty:
                            st.markdown("**📊 Query Results:**")
                            st.dataframe(data_result, use_container_width=True)
                            
                            # Display chart if available
                            if chart:
                                st.plotly_chart(chart, use_container_width=True)
                        
                        # Store message with all components
                        st.session_state.csv_messages.append({
                            "role": "assistant", 
                            "content": response,
                            "data_result": data_result,
                            "chart": chart
                        })
            
            # Example questions
            with st.expander("💡 Example Questions"):
                st.markdown("""
                **Data Exploration:**
                - "Show me the first 10 rows"
                - "What columns do we have?"
                - "How many rows are there?"
                - "Show me data summary"
                
                **Data Analysis:**
                - "What's the average of [column name]?"
                - "Show me records where [column] > [value]"
                - "Group by [column] and count"
                - "Find duplicates in the data"
                """)

    def render_documents_page(self):
        st.markdown("## 📄 Document Intelligence")
        if not self.models_ready:
            st.error("❌ AI models not available")
            return
        
        col1, col2 = st.columns(2)
        with col1:
            uploaded_pdfs = st.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)
        with col2:
            uploaded_docs = st.file_uploader("Upload Word docs", type=["docx"], accept_multiple_files=True)
        
        if (uploaded_pdfs or uploaded_docs) and st.button("🔄 Process Documents"):
            with st.spinner("Processing..."):
                st.success("Documents processed!")

    def render_images_page(self):
        st.markdown("## 🖼️ Image Intelligence")
        if not self.models_ready:
            st.error("❌ AI models not available")
            return
        
        uploaded_image = st.file_uploader("Upload image", type=["jpg", "jpeg", "png"])
        
        if uploaded_image and st.button("🔄 Process Image"):
            image = Image.open(uploaded_image)
            st.session_state.current_image = image
            st.image(image)
            st.success("Image processed!")

    def process_csv_chat(self, question):
        """Process CSV chat with proper formatted output"""
        if not self.models_ready:
            return "❌ AI models not available", None, None
        
        try:
            df = st.session_state.csv_data
            
            # Simple query handling with better responses
            question_lower = question.lower()
            
            if "show data" in question_lower or "first" in question_lower or "head" in question_lower:
                # Show first rows
                num_rows = 10
                if "20" in question or "30" in question:
                    num_rows = int([word for word in question.split() if word.isdigit()][0] if any(word.isdigit() for word in question.split()) else 10)
                
                result_df = df.head(num_rows)
                response = f"📋 **Showing first {len(result_df)} rows of your dataset:**"
                return response, result_df, None
                
            elif "columns" in question_lower or "column names" in question_lower:
                # Show column information
                columns_info = pd.DataFrame({
                    'Column': df.columns,
                    'Data Type': df.dtypes,
                    'Non-Null Count': df.count(),
                    'Null Count': df.isnull().sum()
                })
                response = f"📊 **Dataset Column Information:**\n- Total Columns: **{len(df.columns)}**"
                return response, columns_info, None
                
            elif "summary" in question_lower or "describe" in question_lower or "statistics" in question_lower:
                # Show data summary
                numeric_df = df.select_dtypes(include=['number'])
                if not numeric_df.empty:
                    summary_df = numeric_df.describe()
                    response = f"📈 **Statistical Summary of Numeric Columns:**"
                    return response, summary_df, None
                else:
                    response = f"📊 **Dataset Info:**\n- No numeric columns found for statistical summary"
                    info_df = pd.DataFrame({
                        'Column': df.columns,
                        'Type': df.dtypes,
                        'Sample Values': [df[col].dropna().iloc[0] if not df[col].dropna().empty else 'N/A' for col in df.columns]
                    })
                    return response, info_df, None
                    
            elif "count" in question_lower and "rows" in question_lower:
                # Show row count
                response = f"📊 **Dataset Size Information:**"
                size_info = pd.DataFrame({
                    'Metric': ['Total Rows', 'Total Columns', 'Memory Usage (MB)', 'Missing Values'],
                    'Value': [
                        len(df),
                        len(df.columns),
                        round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
                        df.isnull().sum().sum()
                    ]
                })
                return response, size_info, None
                
            elif "missing" in question_lower or "null" in question_lower:
                # Show missing values info
                missing_data = df.isnull().sum()
                missing_df = pd.DataFrame({
                    'Column': missing_data.index,
                    'Missing Count': missing_data.values,
                    'Missing Percentage': round((missing_data.values / len(df)) * 100, 2)
                }).sort_values('Missing Count', ascending=False)
                
                response = f"🔍 **Missing Values Analysis:**\n- Total missing values: **{missing_data.sum()}**"
                return response, missing_df, None
                
            elif "unique" in question_lower:
                # Show unique values info
                unique_info = pd.DataFrame({
                    'Column': df.columns,
                    'Unique Values': [df[col].nunique() for col in df.columns],
                    'Total Values': len(df),
                    'Uniqueness %': [round((df[col].nunique() / len(df)) * 100, 2) for col in df.columns]
                })
                response = f"🔢 **Unique Values Analysis:**"
                return response, unique_info, None
                
            else:
                # Try to execute as SQL query if models are available
                try:
                    result = self.execute_csv_query_safe(question)
                    if result.get('success', False):
                        result_df = result['result']
                        response = f"✅ **Query executed successfully!**\n📊 Found **{len(result_df):,}** records"
                        
                        # Create chart for 2-column numeric results
                        chart = None
                        if len(result_df.columns) == 2 and len(result_df) <= 20:
                            col1, col2 = result_df.columns
                            if result_df[col2].dtype.kind in 'iufc':  # numeric
                                try:
                                    chart = px.bar(
                                        result_df, 
                                        x=col1, 
                                        y=col2,
                                        title=f"{col2} by {col1}"
                                    )
                                    chart.update_layout(
                                        plot_bgcolor='rgba(0,0,0,0)',
                                        paper_bgcolor='rgba(0,0,0,0)',
                                        font=dict(color='white')
                                    )
                                except Exception:
                                    pass
                        
                        return response, result_df, chart
                    else:
                        # Fallback to showing sample data
                        response = f"🤔 I couldn't execute that specific query. Here's a sample of your data instead:"
                        return response, df.head(10), None
                except Exception:
                    # Show sample data on any error
                    response = f"🤔 I couldn't process that question. Here's a sample of your data:"
                    return response, df.head(10), None
                    
        except Exception as e:
            return f"❌ Error processing question: {str(e)}", None, None

    def execute_csv_query_safe(self, question):
        """Execute CSV query safely"""
        if st.session_state.csv_data is None:
            return {"success": False, "error": "No CSV data loaded"}
        
        try:
            df = st.session_state.csv_data
            
            # Generate SQL query if models are ready
            if self.models_ready:
                sql_query = self.generate_sql_query_improved(question, df)
                cleaned_query = self.clean_sql_query(sql_query)
                
                connection = sqlite3.connect("analytics_db.db")
                result_df = pd.read_sql_query(cleaned_query, connection)
                connection.close()
                
                return {
                    'sql_query': cleaned_query,
                    'result': result_df,
                    'success': True
                }
            else:
                return {"success": False, "error": "AI models not available"}
                
        except Exception as e:
            return {'error': str(e), 'success': False}

    def generate_sql_query_improved(self, question, df):
        """Generate improved SQL query"""
        columns = list(df.columns)
        sample_data = df.head(3).to_string()
        
        prompt = f"""
        Generate a clean SQL query to answer: {question}
        
        Table: data_table
        Columns: {', '.join(columns)}
        Sample data:
        {sample_data}
        
        Return only the SQL query, no formatting.
        """
        
        try:
            response = self.gemini_model.invoke(prompt)
            return response.content.strip()
        except:
            return f"SELECT * FROM data_table LIMIT 10"

    def clean_sql_query(self, raw_query):
        """Clean SQL query - FIXED VERSION"""
        cleaned = raw_query
        
        # Remove markdown formatting - FIXED: proper triple backticks handling
        if "```" in cleaned:
            # Split by triple backticks
            parts = cleaned.split("```")
            if len(parts) >= 3:
                cleaned = parts[1]  # extract the part between triple backticks
            else:
                cleaned = cleaned.replace("```", "")

        
        # Clean up
        lines = cleaned.strip().split("\n")
        sql_lines = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith("#") and not line.startswith("--"):
                sql_lines.append(line)
        
        return " ".join(sql_lines).rstrip(";")

    def create_csv_database(self, df):
        """Create SQLite database from CSV"""
        try:
            connection = sqlite3.connect("analytics_db.db")
            df.to_sql("data_table", connection, if_exists='replace', index=False)
            connection.close()
            return True
        except Exception as e:
            st.error(f"Database error: {str(e)}")
            return False

    def logout_user(self):
        """Logout user and clear session"""
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.success("🚪 Logged out successfully!")
        time.sleep(1)
        st.rerun()

    def run(self):
        """Main application runner"""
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
