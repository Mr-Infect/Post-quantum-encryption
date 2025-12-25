// PCQ Messenger - WebSocket Client
let ws = null;
let currentUser = username;
let encryptionMode = 'hybrid';
let users = new Set();

// DOM Elements
const messagesContainer = document.getElementById('messagesContainer');
const messageForm = document.getElementById('messageForm');
const messageInput = document.getElementById('messageInput');
const userList = document.getElementById('userList');
const userCount = document.getElementById('userCount');
const connectionStatus = document.getElementById('connectionStatus');
const statusText = document.getElementById('statusText');
const encryptionModeSelect = document.getElementById('encryptionModeSelect');
const encryptionBadge = document.getElementById('encryptionMode');

// Connect to WebSocket server
function connect() {
    ws = new WebSocket(serverUrl);

    ws.onopen = () => {
        console.log('Connected to server');
        updateConnectionStatus(true);

        // Register with server
        ws.send(JSON.stringify({
            type: 'register',
            username: currentUser
        }));

        // Send key exchange (placeholder - in production, send real keys)
        ws.send(JSON.stringify({
            type: 'key_exchange',
            classical_pub: 'placeholder_classical_key',
            pq_pub: 'placeholder_pq_key'
        }));
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleMessage(data);
    };

    ws.onclose = () => {
        console.log('Disconnected from server');
        updateConnectionStatus(false);

        // Attempt to reconnect after 3 seconds
        setTimeout(connect, 3000);
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
    };
}

// Handle incoming messages
function handleMessage(data) {
    switch (data.type) {
        case 'welcome':
            handleWelcome(data);
            break;
        case 'user_joined':
            handleUserJoined(data);
            break;
        case 'user_left':
            handleUserLeft(data);
            break;
        case 'message':
            displayMessage(data);
            break;
    }
}

// Handle welcome message
function handleWelcome(data) {
    // Update user list
    users = new Set(data.users);
    updateUserList();

    // Display message history
    if (data.history && data.history.length > 0) {
        // Clear welcome message
        messagesContainer.innerHTML = '';

        data.history.forEach(msg => {
            displayMessage(msg, false);
        });
    }
}

// Handle user joined
function handleUserJoined(data) {
    users.add(data.username);
    updateUserList();

    // Display system message
    displaySystemMessage(`${data.username} joined the chat`);
}

// Handle user left
function handleUserLeft(data) {
    users.delete(data.username);
    updateUserList();

    // Display system message
    displaySystemMessage(`${data.username} left the chat`);
}

// Display a chat message
function displayMessage(data, scroll = true) {
    const isOwn = data.from === currentUser;

    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isOwn ? 'own' : ''}`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = data.from[0].toUpperCase();

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';

    const headerDiv = document.createElement('div');
    headerDiv.className = 'message-header';

    const sender = document.createElement('span');
    sender.className = 'message-sender';
    sender.textContent = data.from;

    const mode = document.createElement('span');
    mode.className = 'message-mode';
    mode.textContent = getModeIcon(data.encryption_mode);

    headerDiv.appendChild(sender);
    headerDiv.appendChild(mode);

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = data.message;

    const time = document.createElement('div');
    time.className = 'message-time';
    time.textContent = formatTime(data.timestamp);

    contentDiv.appendChild(headerDiv);
    contentDiv.appendChild(bubble);
    contentDiv.appendChild(time);

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);

    messagesContainer.appendChild(messageDiv);

    if (scroll) {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
}

// Display system message
function displaySystemMessage(text) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'system-message';
    messageDiv.textContent = text;
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Update user list
function updateUserList() {
    userList.innerHTML = '';
    userCount.textContent = users.size;

    users.forEach(user => {
        if (user === currentUser) return; // Don't show self in list

        const userItem = document.createElement('div');
        userItem.className = 'user-item';

        const avatar = document.createElement('div');
        avatar.className = 'user-avatar';
        avatar.textContent = user[0].toUpperCase();

        const name = document.createElement('div');
        name.className = 'user-name';
        name.textContent = user;

        userItem.appendChild(avatar);
        userItem.appendChild(name);
        userList.appendChild(userItem);
    });
}

// Update connection status
function updateConnectionStatus(connected) {
    const statusDot = connectionStatus.querySelector('.status-dot');

    if (connected) {
        statusDot.classList.remove('disconnected');
        statusText.textContent = 'Connected';
    } else {
        statusDot.classList.add('disconnected');
        statusText.textContent = 'Disconnected';
    }
}

// Send message
messageForm.addEventListener('submit', (e) => {
    e.preventDefault();

    const message = messageInput.value.trim();
    if (!message) return;

    // Send message to server
    ws.send(JSON.stringify({
        type: 'message',
        message: message,
        encryption_mode: encryptionMode
    }));

    // Display own message
    displayMessage({
        from: currentUser,
        message: message,
        encryption_mode: encryptionMode,
        timestamp: new Date().toISOString()
    });

    // Clear input
    messageInput.value = '';
});

// Encryption mode selector
encryptionModeSelect.addEventListener('change', (e) => {
    encryptionMode = e.target.value;
    encryptionBadge.textContent = getModeLabel(encryptionMode);
});

// Helper functions
function getModeIcon(mode) {
    const icons = {
        'hybrid': '🛡️ Hybrid',
        'pq': '🔐 PQ',
        'classical': '🔑 Classical'
    };
    return icons[mode] || icons['hybrid'];
}

function getModeLabel(mode) {
    const labels = {
        'hybrid': 'Hybrid',
        'pq': 'Post-Quantum',
        'classical': 'Classical'
    };
    return labels[mode] || labels['hybrid'];
}

function formatTime(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

// Initialize connection
connect();
