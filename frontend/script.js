const API_URL = 'http://localhost:8000';
const chatContainer = document.getElementById('chatContainer');
const fileInput = document.getElementById('fileInput');
const uploadStatus = document.getElementById('uploadStatus');
const sendBtn = document.getElementById('sendBtn');
const questionInput = document.getElementById('questionInput');
const documentList = document.getElementById('documentList');

let selectedFileId = null; // Default to null to force selection
let docsCount = 0;

// 1. Health Check
async function checkHealth() {
    try {
        const response = await fetch(`${API_URL}/health`);
        const data = await response.json();
        const badge = document.getElementById('backend-status');
        if (data.status === 'healthy') {
            badge.innerHTML = '<i class="fas fa-circle"></i> Backend: Online';
            badge.className = 'status-badge online';
        }
    } catch (error) {
        const badge = document.getElementById('backend-status');
        badge.innerHTML = '<i class="fas fa-circle"></i> Backend: Offline';
        badge.className = 'status-badge offline';
    }
}

// 2. Fetch and Display Documents
async function fetchDocuments() {
    try {
        const response = await fetch(`${API_URL}/api/documents`);
        const docs = await response.json();
        docsCount = docs.length;
        
        documentList.innerHTML = '';
        
        // Add "All Documents" option
        const allItem = document.createElement('div');
        allItem.className = `doc-item ${selectedFileId === 'all' ? 'active' : ''}`;
        allItem.innerHTML = '<i class="fas fa-layer-group"></i> All Documents';
        allItem.onclick = () => selectDocument('all');
        documentList.appendChild(allItem);

        docs.forEach(doc => {
            const div = document.createElement('div');
            div.className = `doc-item ${selectedFileId === doc.file_id ? 'active' : ''}`;
            div.innerHTML = `<i class="far fa-file-pdf"></i> ${doc.filename}`;
            div.onclick = () => selectDocument(doc.file_id);
            documentList.appendChild(div);
        });
    } catch (error) {
        console.error('Error fetching documents', error);
    }
}

function selectDocument(id) {
    selectedFileId = id;
    fetchDocuments(); // Refresh active state
}

// 3. File Upload
fileInput.addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    if (file.type !== 'application/pdf') {
        alert('Please upload a PDF file.');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    uploadStatus.innerText = 'Uploading...';
    uploadStatus.style.color = 'var(--primary)';

    try {
        const response = await fetch(`${API_URL}/api/upload`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        if (response.ok) {
            uploadStatus.innerText = '✅ Uploaded!';
            uploadStatus.style.color = 'var(--accent)';
            addMessage('bot', `I'm indexing "${file.name}" in the background. It will appear in the list shortly.`);
            // Refresh documents list after a delay
            setTimeout(fetchDocuments, 3000);
        } else {
            throw new Error(data.detail || 'Upload failed');
        }
    } catch (error) {
        uploadStatus.innerText = '❌ ' + error.message;
        uploadStatus.style.color = 'var(--danger)';
    }
});

// 4. Chat Logic (Streaming - Bulletproof Version)
async function askQuestion() {
    // 1. Validation
    if (docsCount === 0) {
        addMessage('bot', '<i class="fas fa-exclamation-triangle"></i> Please upload a document first to start chatting.');
        return;
    }
    if (!selectedFileId) {
        addMessage('bot', '<i class="fas fa-info-circle"></i> Please select a document from the list or choose "All Documents" to ask a question.');
        return;
    }

    const question = questionInput.value.trim();
    if (!question) return;

    // UI Updates
    addMessage('user', question);
    questionInput.value = '';
    sendBtn.disabled = true;
    
    // Create the bot message bubble and keep a direct reference to it
    const botMessageEl = addMessage('bot', '<i class="fas fa-spinner fa-spin"></i> Thinking...');

    try {
        const response = await fetch(`${API_URL}/api/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                question: question,
                file_id: selectedFileId 
            })
        });

        if (!response.ok) throw new Error('Failed to reach server');

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullText = '';
        botMessageEl.innerHTML = ''; // Clear spinner directly on the element

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value, { stream: true });
            fullText += chunk;
            
            // Render markdown directly to our saved element reference
            botMessageEl.innerHTML = marked.parse(fullText);
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }

        // Add feedback buttons
        const feedbackDiv = document.createElement('div');
        feedbackDiv.className = 'feedback-container';
        feedbackDiv.innerHTML = `
            <button class="feedback-btn" onclick="sendFeedback('${question.replace(/'/g, "\\'")}', 'up', this)">
                <i class="far fa-thumbs-up"></i> Helpful
            </button>
            <button class="feedback-btn" onclick="sendFeedback('${question.replace(/'/g, "\\'")}', 'down', this)">
                <i class="far fa-thumbs-down"></i> Not helpful
            </button>
        `;
        botMessageEl.appendChild(feedbackDiv);

    } catch (error) {
        console.error(error);
        botMessageEl.innerText = 'Sorry, I couldn\'t reach the server.';
    } finally {
        sendBtn.disabled = false;
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }
}

async function sendFeedback(question, type, btn) {
    try {
        await fetch(`${API_URL}/api/feedback`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question, feedback: type })
        });
        
        // Disable both buttons and highlight selected
        const container = btn.parentElement;
        container.querySelectorAll('button').forEach(b => {
            b.disabled = true;
            b.style.opacity = '0.5';
        });
        btn.classList.add('active');
        btn.style.opacity = '1';
    } catch (error) {
        console.error('Feedback error', error);
    }
}

function addMessage(type, text) {
    const div = document.createElement('div');
    div.className = `message ${type}-message`;
    div.innerHTML = text;
    chatContainer.appendChild(div);
    chatContainer.scrollTop = chatContainer.scrollHeight;
    return div; // Return the element directly
}

// Enter key support
questionInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') askQuestion();
});

// Initial load
checkHealth();
fetchDocuments();
setInterval(checkHealth, 5000);
setInterval(fetchDocuments, 10000); // Check for new indexed docs every 10s
