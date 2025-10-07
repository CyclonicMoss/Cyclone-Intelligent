// AI-Cyclone 7.0 Complete JavaScript Application
class AICyclone {
    constructor() {
        this.currentMode = 'chat';
        this.isLoading = false;
        this.settings = this.loadSettings();
        this.messageHistory = [];
        
        // Voice recognition properties
        this.recognition = null;
        this.synthesis = window.speechSynthesis;
        this.isListening = false;
        this.isSpeaking = false;
        this.lastResponse = '';
        this.selectedVoice = null;
        this.availableVoices = [];
        
        // Word-by-word highlighting properties
        this.currentWordIndex = 0;
        this.wordElements = [];
        this.speechUtterance = null;
        this.wordsPerSecond = 3.5; // Faster speaking rate for better sync
        
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.applyTheme();
        this.loadChatHistory();
        this.setActiveMode('chat');
        
        // Initialize file upload
        this.setupFileUpload();
        
        // Initialize voice recognition
        this.setupVoiceRecognition();
        
        console.log('AI-Cyclone 7.0 initialized');
    }
    
    setupEventListeners() {
        // Send message
        const sendBtn = document.getElementById('send-btn');
        const chatInput = document.getElementById('chat-input');
        
        sendBtn.addEventListener('click', () => this.sendMessage());
        chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // Mode switching
        document.querySelectorAll('.mode-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const mode = link.dataset.mode;
                this.setActiveMode(mode);
            });
        });
        
        // New chat
        document.getElementById('new-chat-btn').addEventListener('click', () => {
            this.clearChat();
        });
        
        // Settings
        document.getElementById('settings-btn').addEventListener('click', () => {
            this.showSettings();
        });
        
        // Theme toggle
        document.getElementById('theme-toggle').addEventListener('change', (e) => {
            this.settings.theme = e.target.checked ? 'light' : 'dark';
            this.saveSettings();
            this.applyTheme();
        });
        
        // Voice toggle
        document.getElementById('voice-toggle').addEventListener('change', (e) => {
            this.settings.voiceEnabled = e.target.checked;
            this.saveSettings();
        });
        
        // Modal close
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('modal-overlay') || e.target.classList.contains('close-btn')) {
                this.hideModals();
            }
        });
        
        // File input
        document.getElementById('file-input').addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.uploadFile(e.target.files[0]);
            }
        });
        
        // Auto-resize textarea
        chatInput.addEventListener('input', () => {
            this.autoResizeTextarea(chatInput);
        });
    }
    
    setupFileUpload() {
        const uploadArea = document.getElementById('file-upload-area');
        const fileInput = document.getElementById('file-input');
        
        if (!uploadArea) return;
        
        // Click to upload
        uploadArea.addEventListener('click', () => {
            fileInput.click();
        });
        
        // Drag and drop
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });
        
        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('dragover');
        });
        
        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                this.uploadFile(files[0]);
            }
        });
    }
    
    setupVoiceRecognition() {
        // Check for Web Speech API support
        if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            this.recognition = new SpeechRecognition();
            
            this.recognition.continuous = false;
            this.recognition.interimResults = true;
            this.recognition.lang = 'en-US';
            
            this.recognition.onstart = () => {
                this.isListening = true;
                this.updateVoiceUI('listening');
            };
            
            this.recognition.onresult = (event) => {
                let transcript = '';
                for (let i = event.resultIndex; i < event.results.length; i++) {
                    transcript += event.results[i][0].transcript;
                }
                this.updateVoiceTranscript(transcript);
            };
            
            this.recognition.onend = () => {
                this.isListening = false;
                this.updateVoiceUI('ready');
                
                const transcriptElement = document.getElementById('voice-text-display');
                const transcript = transcriptElement ? transcriptElement.textContent : '';
                if (transcript && 
                    transcript !== 'Say something or ask a question...' && 
                    transcript !== 'Go ahead, I\'m listening...') {
                    this.sendVoiceMessage(transcript);
                }
            };
            
            this.recognition.onerror = (event) => {
                this.isListening = false;
                this.updateVoiceUI('error', `Error: ${event.error}`);
            };
        } else {
            console.warn('Speech recognition not supported');
        }
        
        // Load and cache best available voices
        this.loadBestVoices();
        
        // Setup voice interface listeners
        this.setupNewVoiceListeners();
    }
    
    loadBestVoices() {
        this.selectedVoice = null;
        this.availableVoices = [];
        
        const loadVoices = () => {
            this.availableVoices = this.synthesis.getVoices();
            
            // Priority order for best quality voices
            const preferredVoices = [
                // Google voices (highest quality)
                'Google US English',
                'Google UK English Female',
                'Google UK English Male',
                
                // Microsoft Edge voices (high quality)
                'Microsoft Aria Online (Natural) - English (United States)',
                'Microsoft Guy Online (Natural) - English (United States)',
                'Microsoft Jenny Online (Natural) - English (United States)',
                
                // Apple voices (good quality on Safari/iOS)
                'Samantha',
                'Alex',
                'Karen',
                
                // Standard fallbacks
                'en-US',
                'en-GB'
            ];
            
            // Find the best available voice
            for (const preferred of preferredVoices) {
                const voice = this.availableVoices.find(v => 
                    v.name.includes(preferred) || v.voiceURI.includes(preferred)
                );
                if (voice) {
                    this.selectedVoice = voice;
                    console.log('Selected voice:', voice.name);
                    break;
                }
            }
            
            // Fallback to first English voice if no preferred found
            if (!this.selectedVoice) {
                this.selectedVoice = this.availableVoices.find(v => v.lang.startsWith('en'));
            }
            
            // Restore saved voice preference if exists
            if (this.settings.selectedVoiceName) {
                const savedVoice = this.availableVoices.find(v => v.name === this.settings.selectedVoiceName);
                if (savedVoice) {
                    this.selectedVoice = savedVoice;
                }
            }
        };
        
        // Load voices immediately if available
        loadVoices();
        
        // Also load when voices change (needed for some browsers)
        if (this.synthesis.onvoiceschanged !== undefined) {
            this.synthesis.onvoiceschanged = loadVoices;
        }
    }
    
    setupNewVoiceListeners() {
        // Main microphone button
        const mainVoiceBtn = document.getElementById('main-voice-btn');
        if (mainVoiceBtn) {
            mainVoiceBtn.addEventListener('click', () => {
                if (this.isListening) {
                    this.stopListening();
                } else {
                    this.startListening();
                }
            });
        }
        
        // Speaker button
        const speakerBtn = document.getElementById('speaker-btn');
        if (speakerBtn) {
            speakerBtn.addEventListener('click', () => {
                this.speakLastResponse();
            });
        }
        
        // Keyboard button - switch back to chat
        const keyboardBtn = document.getElementById('keyboard-btn');
        if (keyboardBtn) {
            keyboardBtn.addEventListener('click', () => {
                this.setActiveMode('chat');
            });
        }
        
        // Back button
        const voiceBackBtn = document.getElementById('voice-back-btn');
        if (voiceBackBtn) {
            voiceBackBtn.addEventListener('click', () => {
                this.setActiveMode('chat');
            });
        }
        
        // Menu button
        const voiceMenuBtn = document.getElementById('voice-menu-btn');
        if (voiceMenuBtn) {
            voiceMenuBtn.addEventListener('click', () => {
                this.showSettings();
            });
        }
    }
    
    updateVoiceUI(state, message = '') {
        const mainBtn = document.getElementById('main-voice-btn');
        const waves = document.getElementById('listening-waves');
        const statusText = document.getElementById('voice-status-text');
        const textDisplay = document.getElementById('voice-text-display');
        
        if (!mainBtn || !waves || !statusText || !textDisplay) return;
        
        switch (state) {
            case 'listening':
                mainBtn.classList.add('listening');
                mainBtn.querySelector('i').className = 'fas fa-stop';
                waves.classList.add('active');
                statusText.textContent = 'Cyclone-Intelligent is listening...';
                textDisplay.classList.remove('empty', 'has-overflow', 'scrolled-to-bottom', 'karaoke-mode');
                textDisplay.classList.add('active');
                textDisplay.innerHTML = '<em>Go ahead, I\'m listening...</em>';
                break;
                
            case 'ready':
                mainBtn.classList.remove('listening');
                mainBtn.querySelector('i').className = 'fas fa-microphone';
                waves.classList.remove('active');
                statusText.textContent = 'Cyclone-Intelligent is ready...';
                textDisplay.classList.remove('active', 'has-overflow', 'scrolled-to-bottom', 'processing', 'karaoke-mode');
                if (textDisplay.classList.contains('empty')) {
                    textDisplay.innerHTML = 'Say something or ask a question...';
                }
                break;
                
            case 'error':
                mainBtn.classList.remove('listening');
                mainBtn.querySelector('i').className = 'fas fa-microphone';
                waves.classList.remove('active');
                statusText.textContent = message || 'Error occurred';
                textDisplay.classList.remove('active', 'has-overflow', 'scrolled-to-bottom', 'processing', 'karaoke-mode');
                textDisplay.classList.add('empty');
                textDisplay.innerHTML = 'Say something or ask a question...';
                break;
                
            case 'processing':
                mainBtn.classList.remove('listening');
                mainBtn.querySelector('i').className = 'fas fa-microphone';
                waves.classList.remove('active');
                statusText.textContent = 'Processing your request...';
                textDisplay.classList.add('processing');
                textDisplay.classList.remove('karaoke-mode');
                break;
        }
    }
    
    startListening() {
        if (this.recognition && !this.isListening) {
            try {
                this.recognition.start();
            } catch (error) {
                console.error('Failed to start recognition:', error);
                this.updateVoiceUI('error', 'Failed to start listening');
            }
        }
    }
    
    stopListening() {
        if (this.recognition && this.isListening) {
            this.recognition.stop();
        }
    }
    
    updateVoiceTranscript(transcript) {
        const textDisplay = document.getElementById('voice-text-display');
        if (textDisplay) {
            textDisplay.classList.remove('empty', 'karaoke-mode');
            textDisplay.classList.add('active');
            textDisplay.textContent = transcript;
        }
    }
    
    // Split text into words and wrap in spans
    prepareTextForHighlighting(text) {
        // Clean text for display
        const cleanText = text
            .replace(/\*\*(.*?)\*\*/g, '$1')
            .replace(/`(.*?)`/g, '$1')
            .replace(/<[^>]*>/g, '')
            .trim();
        
        // Split into words while preserving punctuation
        const words = cleanText.split(/\s+/);
        
        // Wrap each word in a span
        const html = words.map((word, index) => 
            `<span class="voice-word" data-index="${index}">${word}</span>`
        ).join(' ');
        
        return html;
    }
    
    // Highlight word by index
    highlightWord(index) {
        if (index > 0 && this.wordElements[index - 1]) {
            this.wordElements[index - 1].classList.remove('active');
            this.wordElements[index - 1].classList.add('passed');
        }
        
        if (this.wordElements[index]) {
            this.wordElements[index].classList.add('active');
            
            // Scroll into view if needed
            this.wordElements[index].scrollIntoView({
                behavior: 'smooth',
                block: 'nearest',
                inline: 'center'
            });
        }
    }
    
    // Reset all word highlights
    resetWordHighlights() {
        this.wordElements.forEach(word => {
            word.classList.remove('active', 'passed');
        });
        this.currentWordIndex = 0;
    }
    
    checkTextOverflow(element) {
        if (!element) return false;
        
        const hasOverflow = element.scrollHeight > element.clientHeight;
        
        if (hasOverflow) {
            element.classList.add('has-overflow');
            
            // Check if scrolled to bottom
            const scrollHandler = () => {
                const isAtBottom = element.scrollHeight - element.scrollTop <= element.clientHeight + 5;
                if (isAtBottom) {
                    element.classList.add('scrolled-to-bottom');
                } else {
                    element.classList.remove('scrolled-to-bottom');
                }
            };
            
            element.removeEventListener('scroll', scrollHandler);
            element.addEventListener('scroll', scrollHandler);
        } else {
            element.classList.remove('has-overflow', 'scrolled-to-bottom');
        }
        
        return hasOverflow;
    }
    
    formatVoiceResponse(text) {
        // Remove excessive markdown formatting for voice display
        let formatted = text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/`(.*?)`/g, '<code>$1</code>')
            .replace(/\n\n+/g, '</p><p>')
            .replace(/\n/g, '<br>');
        
        // Wrap in paragraph if not already wrapped
        if (!formatted.startsWith('<p>')) {
            formatted = '<p>' + formatted + '</p>';
        }
        
        // Clean up any double paragraph tags
        formatted = formatted.replace(/<\/p><p>/g, '</p>\n<p>');
        
        return formatted;
    }
    
    async sendVoiceMessage(message) {
        if (!message || message === 'Go ahead, I\'m listening...') return;
        
        // Update UI to processing state
        this.updateVoiceUI('processing');
        
        const textDisplay = document.getElementById('voice-text-display');
        const statusText = document.getElementById('voice-status-text');
        
        // Show processing message
        if (textDisplay) {
            textDisplay.classList.add('processing');
            textDisplay.classList.remove('karaoke-mode');
            textDisplay.textContent = 'Processing your request...';
        }
        
        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    message: message,
                    mode: 'voice'
                })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.lastResponse = data.response;
                
                // Display response with word-by-word highlighting
                if (textDisplay) {
                    textDisplay.classList.remove('empty', 'active', 'processing');
                    
                    // Prepare text with word spans
                    const highlightedHTML = this.prepareTextForHighlighting(data.response);
                    textDisplay.innerHTML = highlightedHTML;
                    
                    // Get all word elements
                    this.wordElements = Array.from(textDisplay.querySelectorAll('.voice-word'));
                    this.currentWordIndex = 0;
                    
                    // Enable karaoke mode if setting is enabled (you can add this to settings)
                    if (this.settings.karaokeMode) {
                        textDisplay.classList.add('karaoke-mode');
                    }
                    
                    // Check for overflow
                    setTimeout(() => {
                        this.checkTextOverflow(textDisplay);
                    }, 100);
                }
                
                if (statusText) {
                    statusText.textContent = 'Response ready';
                }
                
                // Auto-speak if enabled
                if (this.settings.voiceEnabled) {
                    setTimeout(() => {
                        this.speakTextWithHighlight(data.response);
                    }, 500);
                }
                
            } else {
                this.updateVoiceUI('error', 'Error processing request');
                if (textDisplay) {
                    textDisplay.classList.remove('processing', 'karaoke-mode');
                    textDisplay.textContent = 'Error processing your request. Please try again.';
                }
                setTimeout(() => {
                    this.updateVoiceUI('ready');
                }, 3000);
            }
        } catch (error) {
            console.error('Error sending voice message:', error);
            this.updateVoiceUI('error', 'Connection error');
            if (textDisplay) {
                textDisplay.classList.remove('processing', 'karaoke-mode');
                textDisplay.textContent = 'Connection error. Please check your internet.';
            }
            setTimeout(() => {
                this.updateVoiceUI('ready');
            }, 3000);
        }
    }
    
    speakLastResponse() {
        const speakerBtn = document.getElementById('speaker-btn');
        const statusText = document.getElementById('voice-status-text');
        
        // If already speaking, stop it
        if (this.isSpeaking) {
            this.synthesis.cancel();
            this.isSpeaking = false;
            this.resetWordHighlights();
            if (speakerBtn) {
                speakerBtn.classList.remove('active');
            }
            if (statusText) {
                statusText.textContent = 'Cyclone-Intelligent is ready...';
            }
            return;
        }
        
        // Get text to speak
        let textToSpeak = this.lastResponse;
        if (!textToSpeak) {
            const textDisplay = document.getElementById('voice-text-display');
            if (textDisplay && !textDisplay.classList.contains('empty')) {
                textToSpeak = textDisplay.textContent;
            }
        }
        
        if (textToSpeak && 
            textToSpeak !== 'Say something or ask a question...' &&
            textToSpeak !== 'Go ahead, I\'m listening...') {
            this.speakTextWithHighlight(textToSpeak);
        }
    }
    
    speakTextWithHighlight(text) {
        if (!this.synthesis) return;
        
        // Stop any ongoing speech
        if (this.isSpeaking) {
            this.synthesis.cancel();
            this.isSpeaking = false;
            this.resetWordHighlights();
            const speakerBtn = document.getElementById('speaker-btn');
            const statusText = document.getElementById('voice-status-text');
            if (speakerBtn) speakerBtn.classList.remove('active');
            if (statusText) statusText.textContent = 'Cyclone-Intelligent is ready...';
            return;
        }
        
        // Clean text for speech
        const cleanText = text
            .replace(/\*\*(.*?)\*\*/g, '$1')
            .replace(/`(.*?)`/g, '$1')
            .replace(/<[^>]*>/g, '')
            .replace(/[•\-]/g, '')
            .replace(/\n+/g, '. ')
            .replace(/\s+/g, ' ')
            .trim();
        
        if (!cleanText) return;
        
        const utterance = new SpeechSynthesisUtterance(cleanText);
        this.speechUtterance = utterance;
        
        // Use selected high-quality voice
        if (this.selectedVoice) {
            utterance.voice = this.selectedVoice;
        }
        
        // Optimize speech parameters
        utterance.rate = 1.0; // Slightly faster for better word sync
        utterance.pitch = 1.0;
        utterance.volume = 1.0;
        
        // Calculate words and timing - improved accuracy
        const words = cleanText.split(/\s+/);
        const totalWords = words.length;
        
        // More accurate timing calculation based on actual speech rate
        const baseRate = utterance.rate;
        const adjustedWordsPerSecond = this.wordsPerSecond * baseRate;
        const estimatedDuration = (totalWords / adjustedWordsPerSecond) * 1000; // in milliseconds
        const timePerWord = estimatedDuration / totalWords;
        
        // Add slight offset to start highlighting a bit earlier
        const timingOffset = 0.85; // Start slightly before to compensate for processing delay
        const adjustedTimePerWord = timePerWord * timingOffset;
        
        const speakerBtn = document.getElementById('speaker-btn');
        const statusText = document.getElementById('voice-status-text');
        
        // Reset highlights
        this.resetWordHighlights();
        
        utterance.onstart = () => {
            this.isSpeaking = true;
            if (speakerBtn) speakerBtn.classList.add('active');
            if (statusText) statusText.textContent = 'Speaking... (click to stop)';
            
            // Start highlighting words immediately
            this.currentWordIndex = 0;
            this.highlightWord(0);
            
            // Progressively highlight words with improved timing
            this.wordHighlightInterval = setInterval(() => {
                this.currentWordIndex++;
                if (this.currentWordIndex < this.wordElements.length) {
                    this.highlightWord(this.currentWordIndex);
                } else {
                    clearInterval(this.wordHighlightInterval);
                }
            }, adjustedTimePerWord);
        };
        
        utterance.onend = () => {
            this.isSpeaking = false;
            if (speakerBtn) speakerBtn.classList.remove('active');
            if (statusText) statusText.textContent = 'Cyclone-Intelligent is ready...';
            
            // Clear interval and reset highlights
            if (this.wordHighlightInterval) {
                clearInterval(this.wordHighlightInterval);
            }
            
            // Mark all words as passed
            this.wordElements.forEach(word => {
                word.classList.remove('active');
                word.classList.add('passed');
            });
            
            // Reset after a delay
            setTimeout(() => {
                this.resetWordHighlights();
                
                // Clear display after speaking completes
                const textDisplay = document.getElementById('voice-text-display');
                if (textDisplay) {
                    textDisplay.classList.add('empty');
                    textDisplay.classList.remove('karaoke-mode');
                    textDisplay.innerHTML = 'Say something or ask a question...';
                }
            }, 3000);
        };
        
        utterance.onerror = (event) => {
            this.isSpeaking = false;
            if (speakerBtn) speakerBtn.classList.remove('active');
            console.error('Speech error:', event);
            if (statusText) statusText.textContent = 'Speech error occurred';
            
            // Clear interval
            if (this.wordHighlightInterval) {
                clearInterval(this.wordHighlightInterval);
            }
            this.resetWordHighlights();
            
            setTimeout(() => {
                if (statusText) statusText.textContent = 'Cyclone-Intelligent is ready...';
            }, 2000);
        };
        
        this.synthesis.speak(utterance);
    }
    
    speakText(text) {
        // Wrapper for backward compatibility
        this.speakTextWithHighlight(text);
    }
    
    setActiveMode(mode) {
        this.currentMode = mode;
        
        // Update active mode in sidebar
        document.querySelectorAll('.mode-link').forEach(link => {
            link.classList.remove('active');
            if (link.dataset.mode === mode) {
                link.classList.add('active');
            }
        });
        
        // Update header
        const modeConfig = this.getModeConfig(mode);
        document.querySelector('.mode-badge i').className = modeConfig.icon;
        const modeBadgeSpan = document.querySelector('.mode-badge span');
        if (modeBadgeSpan) {
            modeBadgeSpan.textContent = mode.charAt(0).toUpperCase() + mode.slice(1);
        }
        document.querySelector('.mode-title').textContent = modeConfig.title;
        document.querySelector('.mode-subtitle').textContent = modeConfig.subtitle;
        
        // Show/hide mode-specific content
        this.updateModeContent(mode);
        
        console.log(`Switched to ${mode} mode`);
    }
    
    getModeConfig(mode) {
        const configs = {
            chat: {
                title: 'Chat Mode',
                subtitle: 'Natural conversation with Cyclone-Intelligent 7.0',
                icon: 'fas fa-comments',
                placeholder: 'Type your message...'
            },
            search: {
                title: 'Search Mode',
                subtitle: 'Search the internet using DuckDuckGo and Wikipedia',
                icon: 'fas fa-search',
                placeholder: 'Search for anything...'
            },
            code: {
                title: 'Code Mode',
                subtitle: 'Programming assistance and code execution',
                icon: 'fas fa-code',
                placeholder: 'Ask about code or request execution...'
            },
            math: {
                title: 'Math Mode',
                subtitle: 'Mathematical calculations and problem solving',
                icon: 'fas fa-calculator',
                placeholder: 'Enter mathematical expression...'
            },
            voice: {
                title: 'Voice Mode',
                subtitle: 'Speech-to-text and text-to-speech interface',
                icon: 'fas fa-microphone',
                placeholder: 'Voice features active...'
            },
            files: {
                title: 'Files Mode',
                subtitle: 'Document analysis and Q&A',
                icon: 'fas fa-file-alt',
                placeholder: 'Upload a file or ask about uploaded content...'
            },
            assistant: {
                title: 'Assistant Mode',
                subtitle: 'Personal tasks, reminders, and organization',
                icon: 'fas fa-user-circle',
                placeholder: 'What can I help you organize today?'
            }
        };
        
        return configs[mode] || configs.chat;
    }
    
    updateModeContent(mode) {
        const chatContainer = document.getElementById('chat-container');
        const fileUploadArea = document.getElementById('file-upload-area');
        const voiceInterface = document.getElementById('voice-interface');
        const chatInput = document.getElementById('chat-input');
        const chatMessages = document.getElementById('chat-messages');
        const chatInputContainer = document.querySelector('.chat-input-container');
        
        // Update placeholder
        const config = this.getModeConfig(mode);
        if (chatInput) {
            chatInput.placeholder = config.placeholder;
        }
        
        // Show/hide mode-specific interfaces
        if (mode === 'voice') {
            // Hide chat elements
            if (chatMessages) chatMessages.style.display = 'none';
            if (chatInputContainer) chatInputContainer.style.display = 'none';
            if (fileUploadArea) fileUploadArea.style.display = 'none';
            
            // Show voice interface
            if (voiceInterface) {
                voiceInterface.style.display = 'flex';
                // Initialize voice UI
                this.updateVoiceUI('ready');
            }
        } else if (mode === 'files') {
            // Show file upload
            if (chatMessages) chatMessages.style.display = 'flex';
            if (chatInputContainer) chatInputContainer.style.display = 'block';
            if (fileUploadArea) fileUploadArea.style.display = 'block';
            if (voiceInterface) voiceInterface.style.display = 'none';
        } else {
            // Show normal chat
            if (chatMessages) chatMessages.style.display = 'flex';
            if (chatInputContainer) chatInputContainer.style.display = 'block';
            if (fileUploadArea) fileUploadArea.style.display = 'none';
            if (voiceInterface) voiceInterface.style.display = 'none';
        }
        
        // Show mode-specific welcome message if no chat history
        if (mode !== 'voice' && this.messageHistory.length === 0) {
            this.showWelcomeMessage(mode);
        }
    }
    
    showWelcomeMessage(mode) {
        const welcomeMessages = {
            chat: "Hello! I'm Cyclone-Intelligent 7.0, your intelligent assistant. I can help you with conversations, answer questions, and assist with various tasks. What would you like to talk about?",
            search: "Welcome to Search Mode! I can search the internet using DuckDuckGo and Wikipedia to find information on any topic. What would you like me to search for?",
            code: "Welcome to Code Mode! I can help you with programming questions, provide code examples, and execute simple Python expressions. What coding challenge can I help you with?",
            math: "Welcome to Math Mode! I can solve mathematical problems, perform calculations, and help with math concepts. What mathematical question do you have?",
            voice: "Welcome to Voice Mode! Click 'Start Listening' to speak to me, and I'll respond with both text and voice. Your voice assistant is ready!",
            files: "Welcome to Files Mode! Upload documents (TXT, JSON, etc.) and I'll analyze them and answer questions about their content.",
            assistant: "Welcome to Assistant Mode! I can help you with personal tasks, remember information, and keep you organized. How can I assist you today?"
        };
        
        const message = welcomeMessages[mode] || welcomeMessages.chat;
        
        // Clear existing welcome message
        const existingWelcome = document.querySelector('.ai-welcome');
        if (existingWelcome) {
            existingWelcome.remove();
        }
        
        this.addMessage('ai', message, 'welcome');
    }
    
    async sendMessage() {
        const chatInput = document.getElementById('chat-input');
        const message = chatInput.value.trim();
        
        if (!message || this.isLoading) return;
        
        // Add user message to chat
        this.addMessage('user', message);
        chatInput.value = '';
        this.autoResizeTextarea(chatInput);
        
        // Show loading
        this.setLoading(true);
        
        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    message: message,
                    mode: this.currentMode
                })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.addMessage('ai', data.response);
                this.lastResponse = data.response;
            } else {
                this.addMessage('ai', data.error || 'Sorry, I encountered an error processing your request.', 'error');
            }
        } catch (error) {
            console.error('Error sending message:', error);
            this.addMessage('ai', 'Sorry, I encountered a connection error. Please try again.', 'error');
        } finally {
            this.setLoading(false);
        }
    }
    
    addMessage(sender, content, type = '') {
        const chatMessages = document.getElementById('chat-messages');
        const messageDiv = document.createElement('div');
        const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        
        messageDiv.className = `message ${sender} ${type}`;
        
        const avatar = sender === 'ai' ? '' : 'U';
        const avatarClass = sender === 'ai' ? 'ai' : 'user';
        
        // Format content (basic markdown support)
        const formattedContent = this.formatMessage(content);
        
        messageDiv.innerHTML = `
            <div class="message-avatar ${avatarClass}">${avatar}</div>
            <div class="message-content">
                <div class="message-bubble">${formattedContent}</div>
                <div class="message-time">${timestamp}</div>
            </div>
        `;
        
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        
        // Store in message history
        this.messageHistory.push({
            sender,
            content,
            timestamp: new Date().toISOString(),
            mode: this.currentMode
        });
        
        // Remove welcome class after first real message
        if (type === 'welcome') {
            messageDiv.classList.add('ai-welcome');
        }
    }
    
    formatMessage(content) {
        // Basic markdown-like formatting
        let formatted = content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/`(.*?)`/g, '<code>$1</code>')
            .replace(/\n/g, '<br>');
        
        // Format code blocks
        formatted = formatted.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
        
        // Format lists
        formatted = formatted.replace(/^• (.+)$/gm, '<li>$1</li>');
        formatted = formatted.replace(/(<li>.*<\/li>)/s, '<ul>$1</ul>');
        
        return formatted;
    }
    
    setLoading(loading) {
        this.isLoading = loading;
        const sendBtn = document.getElementById('send-btn');
        const chatInput = document.getElementById('chat-input');
        
        if (sendBtn) sendBtn.disabled = loading;
        if (chatInput) chatInput.disabled = loading;
        
        if (loading) {
            // Add loading message
            const loadingDiv = document.createElement('div');
            loadingDiv.className = 'message ai loading-message';
            loadingDiv.innerHTML = `
                <div class="message-avatar ai"></div>
                <div class="message-content">
                    <div class="message-bubble">
                        <div class="loading">
                            <span>Thinking</span>
                            <div class="loading-dots">
                                <div class="loading-dot"></div>
                                <div class="loading-dot"></div>
                                <div class="loading-dot"></div>
                            </div>
                        </div>
                    </div>
                </div>
            `;
            
            const chatMessages = document.getElementById('chat-messages');
            if (chatMessages) {
                chatMessages.appendChild(loadingDiv);
                chatMessages.scrollTop = chatMessages.scrollHeight;
            }
        } else {
            // Remove loading message
            const loadingMessage = document.querySelector('.loading-message');
            if (loadingMessage) {
                loadingMessage.remove();
            }
        }
    }
    
    autoResizeTextarea(textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
    }
    
    async uploadFile(file) {
        if (!file) return;
        
        const formData = new FormData();
        formData.append('file', file);
        
        this.setLoading(true);
        this.addMessage('user', `📎 Uploaded: ${file.name}`);
        
        try {
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.addMessage('ai', data.result);
            } else {
                this.addMessage('ai', data.error || 'Failed to upload file.', 'error');
            }
        } catch (error) {
            console.error('Error uploading file:', error);
            this.addMessage('ai', 'Sorry, I encountered an error uploading the file.', 'error');
        } finally {
            this.setLoading(false);
            // Reset file input
            document.getElementById('file-input').value = '';
        }
    }
    
    clearChat() {
        const chatMessages = document.getElementById('chat-messages');
        if (chatMessages) {
            chatMessages.innerHTML = '';
        }
        this.messageHistory = [];
        this.showWelcomeMessage(this.currentMode);
        
        // Clear history on server
        fetch('/api/clear-history', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        }).catch(error => {
            console.error('Error clearing server history:', error);
        });
    }
    
    async loadChatHistory() {
        try {
            const response = await fetch('/api/history');
            const history = await response.json();
            
            if (Array.isArray(history) && history.length > 0) {
                // Load recent messages (limit to last 10)
                const recentHistory = history.slice(0, 10).reverse();
                
                recentHistory.forEach(item => {
                    this.addMessage('user', item.user_message);
                    this.addMessage('ai', item.ai_response);
                });
            } else {
                this.showWelcomeMessage(this.currentMode);
            }
        } catch (error) {
            console.error('Error loading chat history:', error);
            this.showWelcomeMessage(this.currentMode);
        }
    }
    
    showSettings() {
        const modal = document.getElementById('settings-modal');
        const themeToggle = document.getElementById('theme-toggle');
        const voiceToggle = document.getElementById('voice-toggle');
        
        // Update toggle states
        if (themeToggle) themeToggle.checked = this.settings.theme === 'light';
        if (voiceToggle) voiceToggle.checked = this.settings.voiceEnabled;
        
        // Add voice selector and karaoke mode toggle if not already present
        this.addVoiceSelector();
        this.addKaraokeToggle();
        
        if (modal) modal.style.display = 'flex';
    }
    
    addKaraokeToggle() {
        const existingToggle = document.getElementById('karaoke-toggle-group');
        if (existingToggle) return;
        
        const modal = document.querySelector('.modal');
        if (!modal) return;
        
        const karaokeGroup = document.createElement('div');
        karaokeGroup.id = 'karaoke-toggle-group';
        karaokeGroup.className = 'setting-group';
        karaokeGroup.innerHTML = `
            <div class="setting-item">
                <div>
                    <label class="setting-label">Karaoke Mode</label>
                    <p class="setting-description">Show only the currently spoken word (hide others)</p>
                </div>
                <label class="toggle-switch">
                    <input type="checkbox" id="karaoke-toggle" ${this.settings.karaokeMode ? 'checked' : ''}>
                    <span class="toggle-slider"></span>
                </label>
            </div>
        `;
        
        // Insert after voice toggle
        const voiceGroup = document.querySelector('.setting-group');
        if (voiceGroup && voiceGroup.nextSibling) {
            voiceGroup.parentNode.insertBefore(karaokeGroup, voiceGroup.nextSibling);
        } else {
            modal.appendChild(karaokeGroup);
        }
        
        // Add change listener
        const toggle = document.getElementById('karaoke-toggle');
        if (toggle) {
            toggle.addEventListener('change', (e) => {
                this.settings.karaokeMode = e.target.checked;
                this.saveSettings();
            });
        }
    }
    
    addVoiceSelector() {
        const existingSelector = document.getElementById('voice-selector-group');
        if (existingSelector) return;
        
        const modal = document.querySelector('.modal');
        if (!modal) return;
        
        const voiceGroup = document.createElement('div');
        voiceGroup.id = 'voice-selector-group';
        voiceGroup.className = 'setting-group';
        voiceGroup.innerHTML = `
            <label class="setting-label">Voice Selection</label>
            <p class="setting-description">Choose the voice for text-to-speech</p>
            <select id="voice-selector" style="
                width: 100%;
                padding: 10px;
                border-radius: 8px;
                border: 1px solid var(--border-color);
                background-color: var(--bg-secondary);
                color: var(--text-primary);
                font-size: 14px;
                margin-top: 8px;
                cursor: pointer;
            ">
                <option value="">Loading voices...</option>
            </select>
            <button id="test-voice-btn" style="
                margin-top: 12px;
                padding: 8px 16px;
                background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
                color: white;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-size: 14px;
            ">Test Voice</button>
        `;
        
        // Insert before the About section
        const aboutSection = modal.querySelector('.setting-group:last-child');
        if (aboutSection) {
            modal.insertBefore(voiceGroup, aboutSection);
        } else {
            modal.appendChild(voiceGroup);
        }
        
        // Populate voice selector
        setTimeout(() => this.populateVoiceSelector(), 100);
        
        // Add change listener
        const selector = document.getElementById('voice-selector');
        if (selector) {
            selector.addEventListener('change', (e) => {
                const voiceName = e.target.value;
                this.selectedVoice = this.availableVoices.find(v => v.name === voiceName);
                this.settings.selectedVoiceName = voiceName;
                this.saveSettings();
            });
        }
        
        // Add test voice button listener
        const testBtn = document.getElementById('test-voice-btn');
        if (testBtn) {
            testBtn.addEventListener('click', () => {
                this.speakTextWithHighlight("Hello! This is how I sound. I'm Cyclone-Intelligent, your voice assistant with word-by-word highlighting.");
            });
        }
    }
    
    populateVoiceSelector() {
        const selector = document.getElementById('voice-selector');
        if (!selector || !this.availableVoices.length) return;
        
        selector.innerHTML = '';
        
        // Group voices by language
        const englishVoices = this.availableVoices.filter(v => v.lang.startsWith('en'));
        
        if (englishVoices.length === 0) {
            selector.innerHTML = '<option value="">No English voices available</option>';
            return;
        }
        
        englishVoices.forEach(voice => {
            const option = document.createElement('option');
            option.value = voice.name;
            option.textContent = `${voice.name} (${voice.lang})`;
            
            // Mark currently selected voice
            if (this.selectedVoice && voice.name === this.selectedVoice.name) {
                option.selected = true;
            }
            
            selector.appendChild(option);
        });
    }
    
    hideModals() {
        document.querySelectorAll('.modal-overlay').forEach(modal => {
            modal.style.display = 'none';
        });
    }
    
    loadSettings() {
        const defaultSettings = {
            theme: 'dark',
            voiceEnabled: false,
            selectedVoiceName: null,
            karaokeMode: false
        };
        
        try {
            const saved = localStorage.getItem('ai-cyclone-settings');
            return saved ? { ...defaultSettings, ...JSON.parse(saved) } : defaultSettings;
        } catch (error) {
            console.error('Error loading settings:', error);
            return defaultSettings;
        }
    }
    
    saveSettings() {
        try {
            localStorage.setItem('ai-cyclone-settings', JSON.stringify(this.settings));
            
            // Also save to server
            fetch('/api/settings', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(this.settings)
            }).catch(error => {
                console.error('Error saving settings to server:', error);
            });
        } catch (error) {
            console.error('Error saving settings:', error);
        }
    }
    
    applyTheme() {
        document.documentElement.setAttribute('data-theme', this.settings.theme);
    }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.aiCyclone = new AICyclone();
});

// Service Worker registration (optional, for PWA features)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/static/sw.js')
            .then(registration => {
                console.log('SW registered: ', registration);
            })
            .catch(registrationError => {
                console.log('SW registration failed: ', registrationError);
            });
    });
}