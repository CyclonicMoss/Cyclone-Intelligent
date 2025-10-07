import re
import os
import math
import json
import logging
import asyncio
import requests
from datetime import datetime, timedelta
from models import LearningData, UserProfile
from app import db

try:
    from duckduckgo_search import DDGS
    DDGS_AVAILABLE = True
except ImportError:
    DDGS_AVAILABLE = False
    logging.warning("duckduckgo_search not available")

try:
    import wikipedia
    WIKIPEDIA_AVAILABLE = True
except ImportError:
    WIKIPEDIA_AVAILABLE = False
    logging.warning("wikipedia not available")

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    logging.warning("groq not available")

try:
    import cohere
    COHERE_AVAILABLE = True
except ImportError:
    COHERE_AVAILABLE = False
    logging.warning("cohere not available")

# Import Automation module
try:
    from Automation import Automation, TranslateAndExecute
    AUTOMATION_AVAILABLE = True
    logging.info("Automation module loaded successfully")
except ImportError as e:
    AUTOMATION_AVAILABLE = False
    logging.warning(f"Automation module not available: {e}")

class AIServices:
    def __init__(self):
        self.chat_responses = [
            "That's an interesting question! Let me think about that...",
            "I understand what you're asking. Here's my perspective:",
            "Great question! Based on what I know:",
            "I'd be happy to help you with that!",
            "That's a thoughtful inquiry. Let me share some insights:",
        ]
        
        # Initialize Groq client
        self.groq_client = None
        if GROQ_AVAILABLE:
            groq_api_key = os.environ.get("GROQ_API_KEY") or os.environ.get("GroqAPIKey", "")
            if groq_api_key:
                try:
                    self.groq_client = Groq(api_key=groq_api_key)
                    logging.info("Groq client initialized successfully")
                except Exception as e:
                    logging.error(f"Failed to initialize Groq: {e}")
        
        # Initialize Cohere client
        self.cohere_client = None
        if COHERE_AVAILABLE:
            cohere_api_key = os.environ.get("COHERE_API_KEY", "")
            if cohere_api_key:
                try:
                    self.cohere_client = cohere.Client(cohere_api_key)
                    logging.info("Cohere client initialized successfully")
                except Exception as e:
                    logging.error(f"Failed to initialize Cohere: {e}")
        
        # Default location for weather (can be customized)
        self.default_location = "Kanayannur, Kerala, India"

    def _get_weather(self, location=None):
        """Get current weather information"""
        if not location:
            location = self.default_location
        
        try:
            # Using wttr.in API (free, no key required)
            url = f"https://wttr.in/{location}?format=j1"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                current = data['current_condition'][0]
                
                temp_c = current['temp_C']
                temp_f = current['temp_F']
                feels_like = current['FeelsLikeC']
                humidity = current['humidity']
                desc = current['weatherDesc'][0]['value']
                wind_speed = current['windspeedKmph']
                
                weather_info = f"""**Weather in {location}**

Temperature: {temp_c}°C ({temp_f}°F)
Feels Like: {feels_like}°C
Condition: {desc}
Humidity: {humidity}%
Wind Speed: {wind_speed} km/h"""
                
                return weather_info
            else:
                return f"I couldn't fetch weather data for {location}. Please try again."
                
        except Exception as e:
            logging.error(f"Weather API error: {e}")
            return f"I'm having trouble getting weather information right now. Error: {str(e)}"
    
    def _set_alarm(self, duration_minutes, reason=""):
        """Fallback text-based alarm (used if automation fails)"""
        try:
            # Calculate alarm time
            alarm_time = datetime.now() + timedelta(minutes=duration_minutes)
            alarm_time_str = alarm_time.strftime("%I:%M %p")
            
            # Store alarm in database as a learned item
            alarm_key = f"alarm_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            alarm_value = f"{reason} at {alarm_time_str}" if reason else f"Reminder at {alarm_time_str}"
            
            # Note: Actual alarm triggering would require a background task/scheduler
            # For now, we'll just store it
            
            response = f"""Alarm set for {duration_minutes} minutes from now!

Time: {alarm_time_str}
Purpose: {reason if reason else 'General reminder'}

Note: I've recorded this reminder. For actual system alarms, I recommend using your device's built-in alarm app."""
            
            return response
            
        except Exception as e:
            logging.error(f"Alarm setting error: {e}")
            return f"I had trouble setting that alarm: {str(e)}"

    def _execute_automation_sync(self, commands):
        """Execute automation commands synchronously and return results list"""
        try:
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            results = loop.run_until_complete(Automation(commands))
            loop.close()
            return results
        except Exception as e:
            logging.error(f"Automation execution error: {e}")
            return [f"Automation failed: {str(e)}"]

    def _parse_automation_command(self, message):
        """Parse user message and convert to automation command format"""
        message_lower = message.lower().strip()
        commands = []
        
        # Weather queries
        if any(word in message_lower for word in ['weather', 'temperature', 'forecast']):
            # Extract location if provided
            location = None
            if 'in ' in message_lower:
                location = message_lower.split('in ')[-1].strip()
            return None, self._get_weather(location)
        
        # Enhanced Alarm/Timer parsing
        alarm_match = re.search(r'set\s+(?:an|a)?\s*alarm\s+(?:for\s+(\d+(?:\.\d+)?)\s*(min|minute|minutes?)|at\s+(\d{1,2}:\d{2}))', message_lower, re.IGNORECASE)
        if alarm_match:
            if alarm_match.group(2):  # Relative: "for X min"
                minutes = float(alarm_match.group(1))
                reason_match = re.search(r'(for\s+(.+))?$', message_lower)
                reason = reason_match.group(2).strip() if reason_match else ""
                # Use automation for system set
                cmd = f"system set_timer {minutes}"
                commands = [cmd]
                return commands, f"Setting timer for {minutes} minutes..."
            elif alarm_match.group(3):  # Absolute: "at HH:MM"
                alarm_time = alarm_match.group(3)
                cmd = f"system set_alarm {alarm_time}"
                commands = [cmd]
                return commands, f"Setting alarm at {alarm_time}..."
            # Fallback to text if no automation
            if not AUTOMATION_AVAILABLE:
                if alarm_match.group(2):
                    minutes = float(alarm_match.group(1))
                    reason_match = re.search(r'(for\s+(.+))?$', message_lower)
                    reason = reason_match.group(2).strip() if reason_match else ""
                    return None, self._set_alarm(minutes, reason)
        
        # Other automation commands (open, close, etc.)
        if any(cmd in message_lower for cmd in ['open ', 'close ', 'play ', 'content ', 'google search ', 'youtube search ', 'system ']):
            # Simple parsing: split into command list based on keywords
            if 'content ' in message_lower:
                cmd = f"content {message_lower.replace('content ', '').strip()}"
                commands = [cmd]
            elif 'google search ' in message_lower:
                cmd = f"google Search {message_lower.replace('google search ', '').strip()}"
                commands = [cmd]
            elif 'youtube search ' in message_lower:
                cmd = f"youtube Search {message_lower.replace('youtube search ', '').strip()}"
                commands = [cmd]
            elif 'play ' in message_lower:
                cmd = f"play {message_lower.replace('play ', '').strip()}"
                commands = [cmd]
            elif 'open ' in message_lower:
                cmd = f"open {message_lower.replace('open ', '').strip()}"
                commands = [cmd]
            elif 'close ' in message_lower:
                cmd = f"close {message_lower.replace('close ', '').strip()}"
                commands = [cmd]
            elif 'system ' in message_lower or any(sys_cmd in message_lower for sys_cmd in ['mute', 'volume up', 'screenshot']):
                cmd = f"system {message_lower.replace('system ', '').strip() if 'system ' in message_lower else message_lower}"
                commands = [cmd]
            else:
                commands = [message_lower]  # Fallback
            
            return commands, "Executing your command..."
        
        # Learning commands
        if any(phrase in message_lower for phrase in ['learn that', 'remember that', 'save that', 'note that']):
            return "I can save notes for you! Say 'learn that [information]' and I'll remember it."
        
        else:
            return None, None  # No automation

    def _is_learning_command(self, message):
        """Check if learning command"""
        message_lower = message.lower()
        return any(phrase in message_lower for phrase in [
            'learn that', 'remember that', 'save that', 'note that',
            'my name is', 'i am', "i'm", 'call me',
            'my age is', 'born on', 'birthday is',
            'favorite color', 'favourite color'
        ])

    def _handle_learning_command(self, message, session_id):
        """Handle learning commands"""
        message_lower = message.lower()
        
        # Simple parsing for personal info
        if 'my name is' in message_lower:
            name = message.split('my name is')[-1].strip()
            key = 'name'
            value = name
        elif any(phrase in message_lower for phrase in ['i am ', "i'm "]):
            # Extract age or other info
            info = message.split('i am')[-1].strip() if 'i am' in message_lower else message.split("i'm")[-1].strip()
            key = 'personal_info'
            value = f"I am {info}"
        elif 'learn that' in message_lower:
            parts = message_lower.split('learn that')[-1].strip()
            if ' is ' in parts:
                key, value = parts.split(' is ', 1)
                key = key.strip()
                value = value.strip()
            else:
                key = 'general'
                value = parts
        else:
            key = 'general'
            value = message
        
        # Save to LearningData
        try:
            existing = LearningData.query.filter_by(session_id=session_id, key=key).first()
            if existing:
                existing.value = value
            else:
                learning_data = LearningData(session_id=session_id, key=key, value=value)
                db.session.add(learning_data)
            db.session.commit()
            return f"I've learned: {key} = {value}"
        except Exception as e:
            logging.error(f"Learning save error: {e}")
            return "I tried to learn that, but had an issue saving it."

    def _check_learned_data(self, message, session_id):
        """Check if message matches learned data"""
        try:
            learned = LearningData.query.filter_by(session_id=session_id).all()
            message_lower = message.lower()
            for item in learned:
                if item.key.lower() in message_lower or item.value.lower() in message_lower:
                    return f"Based on what I remember: {item.value}"
            return None
        except Exception as e:
            logging.error(f"Learned data check error: {e}")
            return None

    def chat_response(self, message, session_id):
        """Generate a chat response with all features"""
        # Check for learning command
        if self._is_learning_command(message):
            return self._handle_learning_command(message, session_id)
        
        # Check learned data
        learned_response = self._check_learned_data(message, session_id)
        if learned_response:
            return learned_response
        
        # Check for automation
        commands, initial_response = self._parse_automation_command(message)
        if commands and AUTOMATION_AVAILABLE:
            try:
                results = self._execute_automation_sync(commands)
                # Build response from results
                if results:
                    formatted_results = "\n\n".join([str(r) for r in results if r])
                    return f"{initial_response}\n\n{formatted_results}" if initial_response else formatted_results
                return initial_response or "Command executed successfully."
            except Exception as e:
                logging.error(f"Automation error: {e}")
                return f"I tried to execute '{message}', but encountered an error: {str(e)}"
        
        response_msg = initial_response
        if response_msg:
            return response_msg
        
        # Try AI response
        ai_response = self._get_ai_chat_response(message, session_id)
        if ai_response:
            return ai_response
        
        # Fallback
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['hello', 'hi', 'hey']):
            profile = UserProfile.query.filter_by(session_id=session_id).first()
            name = profile.username if profile and profile.username else "there"
            return f"Hello {name}! I'm AI-Cyclone, your intelligent assistant. How can I help you today?"
        
        return "I'm here to help! Try asking me about the weather, set an alarm, open applications, or teach me about yourself."
    
    def voice_response(self, message, session_id):
        """Handle voice mode with all features"""
        # Check for learning
        if self._is_learning_command(message):
            return self._handle_learning_command(message, session_id)
        
        # Check learned data
        learned_response = self._check_learned_data(message, session_id)
        if learned_response:
            return learned_response
        
        # Check automation
        commands, response_msg = self._parse_automation_command(message)
        if commands and AUTOMATION_AVAILABLE:
            try:
                results = self._execute_automation_sync(commands)
                if results:
                    formatted_results = "\n\n".join([str(r) for r in results if r])
                    return f"{response_msg}\n\n{formatted_results}" if response_msg else formatted_results
                return response_msg or "Command executed."
            except:
                pass
        
        if response_msg:
            return response_msg
        
        # AI response
        ai_response = self._get_ai_chat_response(message, session_id, voice_mode=True)
        if ai_response:
            return ai_response
        
        return "I'm listening. How can I help you?"
    
    def _get_user_context(self, session_id):
        """Get user profile context"""
        try:
            profile = UserProfile.query.filter_by(session_id=session_id).first()
            if profile:
                return f"User's name is {profile.full_name} (username: {profile.username}). "
            return ""
        except:
            return ""
    
    def _check_personal_info(self, message, session_id):
        """Check personal info"""
        return self._check_learned_data(message, session_id)
    
    def _get_ai_chat_response(self, message, session_id=None, voice_mode=False):
        """Get AI response"""
        user_context = self._get_user_context(session_id) if session_id else ""
        
        system_message = f"You are AI-Cyclone 7.0. {user_context}Be helpful, clear, and conversational."
        
        if self.groq_client:
            try:
                chat_completion = self.groq_client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": message}
                    ],
                    model="llama-3.3-70b-versatile",
                    temperature=0.7,
                    max_tokens=512 if voice_mode else 1024,
                )
                return chat_completion.choices[0].message.content
            except Exception as e:
                logging.error(f"Groq error: {e}")
        
        return None
    
    def search_response(self, query):
        """Search functionality"""
        return "Search feature - use DuckDuckGo or Wikipedia"
    
    def math_response(self, problem):
        """Math solver"""
        return "Math calculation feature"
    
    def code_response(self, request):
        """Code helper"""
        return "Code assistance feature"
    
    def process_file(self, filepath, filename):
        """File processor"""
        return f"File {filename} processed"

    def assistant_response(self, message, session_id):
        """Assistant mode response"""
        return """**Personal Assistant Mode - Enhanced**

I can help you with:

**Memory & Learning:**
• Personal details: "My name is Nazeeh", "I am 17 years old"
• Preferences: "Learn that my favorite color is black and blue"
• Facts: "Remember that my birthday is Jan 9, 2009"
• Query: "What is my name?", "How old am I?"

**Automation Commands:**
• Open apps: "open chrome", "open whatsapp"
• Play videos: "play Mr Beast on youtube"
• Write content: "write me a letter for sick leave"
• Search: "google search python tutorial"
• System: "screenshot", "volume up", "mute"
• Alarms: "set an alarm for 1 min", "set an alarm at 1:30"

**Utilities:**
• Weather: "What's the weather today?", "weather in Mumbai"
• Alarms: "set an alarm for 5 minutes for prayer"

What would you like me to help you with?"""