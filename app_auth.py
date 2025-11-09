#Purely Working  on PDF and Image

import streamlit as st
import os
import time
import json
import hashlib
from PIL import Image
from PyPDF2 import PdfReader
import google.generativeai as genai
import docx  # python-docx for Word files
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains.question_answering import load_qa_chain
from langchain.prompts import PromptTemplate
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

class AuthenticationManager:
    def __init__(self):
        self.users_file = "users.json"
        self.ensure_users_file()
    
    def ensure_users_file(self):
        """Create users file if it doesn't exist"""
        if not os.path.exists(self.users_file):
            with open(self.users_file, 'w') as f:
                json.dump({}, f)
    
    def hash_password(self, password):
        """Hash password for security"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def register_user(self, username, password, email):
        """Register a new user"""
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
            
            if username in users:
                return False, "❌ Username already exists!"
            
            users[username] = {
                "password": self.hash_password(password),
                "email": email,
                "created_at": datetime.now().isoformat(),
                "login_count": 0
            }
            
            with open(self.users_file, 'w') as f:
                json.dump(users, f, indent=4)
            
            return True, "✅ Registration successful! Please login."
        
        except Exception as e:
            return False, f"❌ Registration failed: {str(e)}"
    
    def login_user(self, username, password):
        """Authenticate user login"""
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
            
            if username not in users:
                return False, "❌ Username not found! Please register first."
            
            if users[username]["password"] != self.hash_password(password):
                return False, "❌ Invalid password!"
            
            # Update login count
            users[username]["login_count"] += 1
            users[username]["last_login"] = datetime.now().isoformat()
            
            with open(self.users_file, 'w') as f:
                json.dump(users, f, indent=4)
            
            return True, f"✅ Welcome back, {username}!"
        
        except Exception as e:
            return False, f"❌ Login failed: {str(e)}"
    
    def get_user_info(self, username):
        """Get user information"""
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
            return users.get(username, {})
        except:
            return {}

class MultiModalPDFRAGChatbot:
    def __init__(self):
        self.auth_manager = AuthenticationManager()
        self.initialize_session_state()
        if st.session_state.get('authenticated', False):
            self.setup_models()
    
    def initialize_session_state(self):
        """Initialize session state variables"""
        if "authenticated" not in st.session_state:
            st.session_state.authenticated = False
        if "username" not in st.session_state:
            st.session_state.username = ""
        if "messages" not in st.session_state:
            st.session_state.messages = []
        if "current_image" not in st.session_state:
            st.session_state.current_image = None
        if "document_vector_store" not in st.session_state:
            st.session_state.document_vector_store = None
        if "processed_files" not in st.session_state:
            st.session_state.processed_files = []
        if "document_content" not in st.session_state:
            st.session_state.document_content = ""
    
    def setup_models(self):
        """Setup AI models with Gemini 2.0 Flash"""
        try:
            self.gemini_model = ChatGoogleGenerativeAI(
                model="gemini-2.0-flash",
                temperature=0.3
            )
            self.gemini_vision = genai.GenerativeModel('gemini-2.0-flash-exp')
            self.embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
        except Exception as e:
            st.error(f"❌ Error setting up AI models: {str(e)}")

    # ==============================================
    # AUTHENTICATION INTERFACE
    # ==============================================
    
    def render_login_page(self):
        """Render login and registration page"""
        st.set_page_config(
            page_title="MultiModal PDF RAG Chatbot - Login",
            page_icon="🔐",
            layout="centered"
        )
        
        st.markdown("""
        <div style='text-align: center; padding: 2rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 10px; margin-bottom: 2rem;'>
            <h1 style='color: white; margin: 0;'>🤖 MultiModal PDF RAG Chatbot</h1>
            <p style='color: white; margin: 0.5rem 0 0 0; opacity: 0.9;'>Secure AI-Powered Document Analysis Platform</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Login/Register tabs
        tab1, tab2 = st.tabs(["🔑 Login", "📝 Register"])
        
        with tab1:
            self.render_login_form()
        
        with tab2:
            self.render_register_form()
        
        # Footer
        st.markdown("---")
        st.markdown("""
        <div style='text-align: center; color: #666; font-size: 0.8rem;'>
            <p>🔒 Secure Authentication • 🤖 AI-Powered Analysis • 📄 Multi-Format Support</p>
        </div>
        """, unsafe_allow_html=True)
    
    def render_login_form(self):
        """Render login form"""
        st.subheader("🔑 Login to Your Account")
        
        with st.form("login_form"):
            username = st.text_input("👤 Username", placeholder="Enter your username")
            password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
            
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                submitted = st.form_submit_button("🚀 Login", type="primary", use_container_width=True)
            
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
                    st.error("❌ Please fill in all fields!")
    
    def render_register_form(self):
        """Render registration form"""
        st.subheader("📝 Create New Account")
        
        with st.form("register_form"):
            username = st.text_input("👤 Choose Username", placeholder="Enter desired username")
            email = st.text_input("📧 Email Address", placeholder="Enter your email")
            password = st.text_input("🔒 Create Password", type="password", placeholder="Create a secure password")
            confirm_password = st.text_input("🔒 Confirm Password", type="password", placeholder="Confirm your password")
            
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                submitted = st.form_submit_button("✅ Register", type="secondary", use_container_width=True)
            
            if submitted:
                if username and email and password and confirm_password:
                    if password != confirm_password:
                        st.error("❌ Passwords don't match!")
                    elif len(password) < 6:
                        st.error("❌ Password must be at least 6 characters!")
                    else:
                        success, message = self.auth_manager.register_user(username, password, email)
                        if success:
                            st.success(message)
                        else:
                            st.error(message)
                else:
                    st.error("❌ Please fill in all fields!")

    # ==============================================
    # IMAGE PROCESSING
    # ==============================================
    
    def process_image(self, uploaded_image):
        """Process uploaded image"""
        try:
            image = Image.open(uploaded_image)
            st.session_state.current_image = image
            
            # Remove previous image from processed files list
            st.session_state.processed_files = [f for f in st.session_state.processed_files if not f.startswith("🖼️")]
            st.session_state.processed_files.append(f"🖼️ {uploaded_image.name}")
            
            return True, "✅ Image processed successfully!"
        except Exception as e:
            return False, f"❌ Error processing image: {str(e)}"
    
    def analyze_image(self, question=""):
        """Analyze image using Gemini Vision"""
        if st.session_state.current_image is None:
            return "❌ No image uploaded. Please upload an image first."
        
        try:
            image = st.session_state.current_image
            
            if question:
                prompt = f"""Analyze this image carefully and answer the following question: {question}
                
                Provide a detailed response including:
                - Direct answer to the question
                - Relevant visual details from the image
                - Any text you can see in the image
                - Context and additional observations"""
            else:
                prompt = """Analyze this image in comprehensive detail. Provide information about:
                
                1. Objects and people you can see
                2. Any text visible in the image
                3. Colors, lighting, and composition
                4. Context and setting
                5. Any other relevant details"""
            
            response = self.gemini_vision.generate_content([prompt, image])
            return f"🖼️ **Image Analysis:**\n\n{response.text}"
            
        except Exception as e:
            return f"❌ Error analyzing image: {str(e)}"

    # ==============================================
    # PDF PROCESSING
    # ==============================================
    
    def extract_pdf_text(self, pdf_files):
        """Extract text from PDF files"""
        text = ""
        successfully_processed = []
        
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
                    successfully_processed.append(f"📄 {pdf_file.name}")
                else:
                    st.warning(f"⚠️ No text found in {pdf_file.name}")
                    
            except Exception as e:
                st.error(f"❌ Error reading {pdf_file.name}: {str(e)}")
        
        return text, successfully_processed

    # ==============================================
    # WORD PROCESSING
    # ==============================================
    
    def extract_word_text(self, word_files):
        """Extract text from Word files"""
        text = ""
        successfully_processed = []
        
        for word_file in word_files:
            try:
                doc = docx.Document(word_file)
                word_text = ""
                
                # Extract paragraphs
                for paragraph in doc.paragraphs:
                    if paragraph.text.strip():
                        word_text += paragraph.text + "\n"
                
                # Extract tables
                for table in doc.tables:
                    for row in table.rows:
                        row_text = " | ".join([cell.text.strip() for cell in row.cells])
                        if row_text.strip():
                            word_text += row_text + "\n"
                
                if word_text.strip():
                    text += f"\n--- {word_file.name} ---\n{word_text}\n"
                    successfully_processed.append(f"📝 {word_file.name}")
                else:
                    st.warning(f"⚠️ No text found in {word_file.name}")
                    
            except Exception as e:
                st.error(f"❌ Error reading {word_file.name}: {str(e)}")
        
        return text, successfully_processed

    # ==============================================
    # DOCUMENT RAG PROCESSING
    # ==============================================
    
    def create_text_chunks(self, text):
        """Split text into chunks for better processing"""
        if not text or not text.strip():
            return []
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=10000,
            chunk_overlap=1000,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        chunks = text_splitter.split_text(text)
        return [chunk for chunk in chunks if chunk.strip()]
    
    def create_vector_store(self, text_chunks):
        """Create vector store from text chunks"""
        try:
            if not text_chunks:
                return False, "❌ No text chunks to process"
            
            vector_store = FAISS.from_texts(text_chunks, self.embeddings)
            st.session_state.document_vector_store = vector_store
            return True, f"✅ Created vector store with {len(text_chunks)} chunks"
            
        except Exception as e:
            return False, f"❌ Error creating vector store: {str(e)}"
    
    def query_documents(self, question):
        """Query documents using RAG with Gemini 2.0 Flash"""
        if st.session_state.document_vector_store is None:
            return "❌ No documents processed. Please upload and process PDF/Word files first."
        
        try:
            # Get relevant document chunks
            docs = st.session_state.document_vector_store.similarity_search(question, k=4)
            
            if not docs:
                return "❌ No relevant information found in the documents."
            
            # Create enhanced prompt template
            prompt_template = """
            You are an expert document analyst. Answer the question based on the provided document context.
            
            Instructions:
            - Provide detailed, accurate answers based solely on the context
            - Include specific quotes and page references when available
            - If the answer is not in the context, clearly state that
            - Structure your response clearly with bullet points or sections when appropriate
            - Be comprehensive but concise
            
            Context from documents:
            {context}
            
            Question: {question}
            
            Detailed Answer:
            """
            
            prompt = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "question"]
            )
            
            # 🔧 FIXED: Use invoke() instead of deprecated __call__()
            chain = load_qa_chain(self.gemini_model, chain_type="stuff", prompt=prompt)
            
            response = chain.invoke(
                {"input_documents": docs, "question": question},
                return_only_outputs=True
            )
            
            return f"📚 **Document Analysis:**\n\n{response['output_text']}"
            
        except Exception as e:
            return f"❌ Error querying documents: {str(e)}"

    # ==============================================
    # UNIFIED QUERY PROCESSING
    # ==============================================
    
    def process_query(self, question):
        """Process user query across all available data sources"""
        responses = []
        question_lower = question.lower()
        
        # Determine what the user is asking about
        image_keywords = ['image', 'picture', 'photo', 'visual', 'see', 'show', 'look', 'view']
        doc_keywords = ['document', 'text', 'file', 'pdf', 'word', 'content', 'paper']
        
        asking_about_image = any(keyword in question_lower for keyword in image_keywords)
        asking_about_docs = any(keyword in question_lower for keyword in doc_keywords)
        
        # If asking specifically about image
        if asking_about_image and st.session_state.current_image is not None:
            image_response = self.analyze_image(question)
            responses.append(image_response)
        
        # If asking specifically about documents or general question with docs available
        if (asking_about_docs or not asking_about_image) and st.session_state.document_vector_store is not None:
            doc_response = self.query_documents(question)
            responses.append(doc_response)
        
        # If no specific target and image is available but no docs
        if not responses and st.session_state.current_image is not None:
            image_response = self.analyze_image(question)
            responses.append(image_response)
        
        if not responses:
            return "❌ No data sources available. Please upload an image, PDF, or Word file first."
        
        return "\n\n---\n\n".join(responses)

    # ==============================================
    # MAIN CHATBOT INTERFACE
    # ==============================================
    
    def render_header(self):
        """Render header with user info and logout"""
        col1, col2, col3 = st.columns([3, 2, 1])
        
        with col1:
            st.markdown(f"### 👋 Welcome, **{st.session_state.username}**!")
        
        with col2:
            user_info = self.auth_manager.get_user_info(st.session_state.username)
            if user_info:
                st.markdown(f"*Login Count: {user_info.get('login_count', 0)}*")
        
        with col3:
            if st.button("🚪 Logout", type="secondary"):
                st.session_state.authenticated = False
                st.session_state.username = ""
                st.session_state.messages = []
                st.session_state.current_image = None
                st.session_state.document_vector_store = None
                st.session_state.processed_files = []
                st.session_state.document_content = ""
                st.success("✅ Logged out successfully!")
                time.sleep(1)
                st.rerun()
    
    def render_file_upload_section(self):
        """Render file upload section in sidebar"""
        st.sidebar.header("📁 Upload Files")
        
        # Image Upload Section
        st.sidebar.subheader("🖼️ Image Upload")
        uploaded_image = st.sidebar.file_uploader(
            "Choose an image file",
            type=["jpg", "jpeg", "png", "gif", "bmp", "webp"],
            key="image_uploader",
            help="Upload JPG, PNG, GIF, BMP, or WebP images"
        )
        
        if uploaded_image:
            if st.sidebar.button("🔄 Process Image", key="process_image"):
                with st.spinner("Processing image..."):
                    success, message = self.process_image(uploaded_image)
                    if success:
                        st.sidebar.success(message)
                    else:
                        st.sidebar.error(message)
        
        st.sidebar.divider()
        
        # Document Upload Section
        st.sidebar.subheader("📄 Document Upload")
        
        # PDF Upload
        uploaded_pdfs = st.sidebar.file_uploader(
            "Choose PDF files",
            type="pdf",
            accept_multiple_files=True,
            key="pdf_uploader",
            help="Upload one or more PDF files"
        )
        
        # Word Upload
        uploaded_words = st.sidebar.file_uploader(
            "Choose Word files",
            type=["docx", "doc"],
            accept_multiple_files=True,
            key="word_uploader",
            help="Upload DOC or DOCX files"
        )
        
        # Process Documents Button
        if (uploaded_pdfs or uploaded_words):
            if st.sidebar.button("🔄 Process Documents", key="process_docs"):
                with st.spinner("Processing documents..."):
                    all_text = ""
                    all_processed_files = []
                    
                    # Process PDFs
                    if uploaded_pdfs:
                        pdf_text, pdf_files = self.extract_pdf_text(uploaded_pdfs)
                        all_text += pdf_text
                        all_processed_files.extend(pdf_files)
                    
                    # Process Word files
                    if uploaded_words:
                        word_text, word_files = self.extract_word_text(uploaded_words)
                        all_text += word_text
                        all_processed_files.extend(word_files)
                    
                    if all_text.strip():
                        # Store document content
                        st.session_state.document_content = all_text
                        
                        # Create text chunks and vector store
                        text_chunks = self.create_text_chunks(all_text)
                        
                        if text_chunks:
                            success, message = self.create_vector_store(text_chunks)
                            if success:
                                # Update processed files list (remove old docs first)
                                st.session_state.processed_files = [
                                    f for f in st.session_state.processed_files 
                                    if not (f.startswith("📄") or f.startswith("📝"))
                                ]
                                st.session_state.processed_files.extend(all_processed_files)
                                
                                st.sidebar.success(message)
                            else:
                                st.sidebar.error(message)
                        else:
                            st.sidebar.error("❌ No valid text chunks created")
                    else:
                        st.sidebar.error("❌ No readable text extracted from documents")
    
    def render_status_section(self):
        """Render current status of processed files"""
        st.sidebar.subheader("📊 Status")
        
        if st.session_state.processed_files:
            st.sidebar.write("**Processed Files:**")
            for file in st.session_state.processed_files:
                st.sidebar.write(file)
        else:
            st.sidebar.info("No files processed yet")
        
        # Data status indicators
        col1, col2 = st.sidebar.columns(2)
        
        with col1:
            if st.session_state.current_image is not None:
                st.success("🖼️ Image Ready")
            else:
                st.info("🖼️ No Image")
        
        with col2:
            if st.session_state.document_vector_store is not None:
                st.success("📚 Docs Ready")
            else:
                st.info("📚 No Docs")
        
        st.sidebar.divider()
        
        # Clear all data button
        if st.sidebar.button("🗑️ Clear All Data", key="clear_data", type="secondary"):
            st.session_state.messages = []
            st.session_state.current_image = None
            st.session_state.document_vector_store = None
            st.session_state.processed_files = []
            st.session_state.document_content = ""
            st.sidebar.success("✅ All data cleared!")
            time.sleep(1)
            st.rerun()
    
    def render_chatbot_interface(self):
        """Render main chatbot interface"""
        st.set_page_config(
            page_title="MultiModal PDF RAG Chatbot",
            page_icon="🤖",
            layout="wide"
        )
        
        st.title("🤖 MultiModal PDF RAG Chatbot")
        st.markdown("*Chat with your **Images**, **PDFs**, and **Word documents** using **Gemini 2.0 Flash***")
        
        # Header with user info
        self.render_header()
        st.divider()
        
        # Sidebar for file uploads
        with st.sidebar:
            self.render_file_upload_section()
            st.divider()
            self.render_status_section()
        
        # Main content area
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.header("💬 Chat Interface")
            
            # Display chat history
            for message in st.session_state.messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
            
            # Chat input
            if prompt := st.chat_input("Ask me anything about your uploaded files..."):
                # Add user message to chat history
                st.session_state.messages.append({"role": "user", "content": prompt})
                
                # Display user message
                with st.chat_message("user"):
                    st.markdown(prompt)
                
                # Generate and display assistant response
                with st.chat_message("assistant"):
                    with st.spinner("Analyzing your question..."):
                        start_time = time.time()
                        response = self.process_query(prompt)
                        processing_time = time.time() - start_time
                        
                        st.markdown(response)
                        st.caption(f"*⚡ Processing time: {processing_time:.2f} seconds*")
                        
                        # Add assistant response to chat history
                        st.session_state.messages.append({"role": "assistant", "content": response})
        
        with col2:
            # Display current image if available
            if st.session_state.current_image is not None:
                st.subheader("🖼️ Current Image")
                st.image(st.session_state.current_image, caption="Uploaded Image", use_container_width=True)
                
                # Quick image analysis buttons
                st.write("**Quick Analysis:**")
                if st.button("🔍 Analyze Image", key="quick_analyze"):
                    with st.spinner("Analyzing..."):
                        analysis = self.analyze_image()
                        st.session_state.messages.append({"role": "assistant", "content": analysis})
                        st.rerun()
            
            # Show usage examples
            with st.expander("💡 Example Questions"):
                st.markdown("""
                **For Images:**
                - "What do you see in this image?"
                - "Extract all text from this image"
                - "Describe the main objects"
                - "What colors are prominent?"
                
                **For Documents:**
                - "Summarize the main points"
                - "What is mentioned about [topic]?"
                - "Find information about [keyword]"
                - "List the key conclusions"
                
                **Combined:**
                - "Compare the image with document content"
                - "What insights can you provide?"
                """)

    # ==============================================
    # MAIN APPLICATION
    # ==============================================
    
    def run(self):
        """Main application entry point"""
        # Check authentication status
        if not st.session_state.authenticated:
            self.render_login_page()
        else:
            self.render_chatbot_interface()

# ==============================================
# RUN APPLICATION
# ==============================================

if __name__ == "__main__":
    try:
        app = MultiModalPDFRAGChatbot()
        app.run()
    except Exception as e:
        st.error(f"❌ Application Error: {str(e)}")
        st.info("Please check your API keys and dependencies.")
