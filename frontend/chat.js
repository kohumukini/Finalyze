const chatConversation = document.getElementById('chat-conversation');
const chatForm = document.querySelector('.chat-form');
const ragSearch = document.getElementById('rag-search');

const conversationHistory = []; 

const API_BASE_URL = (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
  ? 'http://127.0.0.1:8000'           
  : 'https://finalyze-jfka.onrender.com';         

function createBubble(text, type) {
  const bubble = document.createElement('div');
  bubble.className = `chat-bubble ${type === 'user' ? 'user-bubble' : 'llm-bubble'}`;
  
  if (type === 'user') bubble.textContent = text; 
  else bubble.innerHTML = DOMPurify.sanitize(marked.parse(text));

  chatConversation.appendChild(bubble);
  chatConversation.scrollTop = chatConversation.scrollHeight;
}

// Shown beside the "Chat" heading. Kept out of conversationHistory, so the models never see it.
async function showLoadedFilings() {
  const container = document.getElementById('loaded-filings');
  const addLine = (text) => {
    const line = document.createElement('p');
    line.textContent = text;
    container.appendChild(line);
    return line;
  };

  try {
    const response = await fetch(`${API_BASE_URL}/docs`);
    if (!response.ok) throw new Error(`GET /docs returned ${response.status}`);

    for (const filing of await response.json()) {
      if (!filing.filing_url) {
        addLine(`Loaded ${filing.document_name}`);
        continue;
      }
      const link = document.createElement('a');
      link.href = filing.filing_url;
      link.textContent = 'View on SEC';
      link.target = '_blank';
      link.rel = 'noreferrer';
      addLine(`Loaded ${filing.ticker} 10-K Report: `).appendChild(link);
    }
  } catch (error) {
    console.error(error);
    addLine('Could not load the filing link.');
  }
}

showLoadedFilings();

chatForm.addEventListener('submit', async (event) => {
  event.preventDefault();

  const message = ragSearch.value.trim();
  if (!message) {
    return;
  }

  createBubble(message, 'user');
  ragSearch.value = '';

  const thinkingBubble = document.createElement('div');
  thinkingBubble.className = 'chat-bubble llm-bubble';
  thinkingBubble.textContent = 'Thinking...';
  chatConversation.appendChild(thinkingBubble);
  chatConversation.scrollTop = chatConversation.scrollHeight;

  try {
    const response = await fetch(`${API_BASE_URL}/chat/model`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ 
        message: message, 
        previous_conversation: conversationHistory.slice(-6)
      }),
    });

    thinkingBubble.remove();

    if (response.status === 429) {
      createBubble('Rate limit exceeded. Please try again in a few minutes.', 'llm');
    } else if (!response.ok) {
      createBubble('Something went wrong generating a response. Please try again.', 'llm');
    } else {
      const data = await response.json();
      conversationHistory.push({
        role: 'user', 
        content: message
      }, {
        role: 'assistant', 
        content: data.response.slice(0, 4000)
      }); 

      createBubble(data.response, 'llm');
    }
  } catch (error) {
    thinkingBubble.remove();
    createBubble('Unable to reach the chat backend.', 'llm');
  }
});
