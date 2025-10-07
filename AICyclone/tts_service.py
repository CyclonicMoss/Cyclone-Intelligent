import os
import logging
import asyncio
import edge_tts
from pathlib import Path
import re

try:
    import edge_tts
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False
    logging.warning("edge-tts not available. Install: pip install edge-tts")

class TTSService:
    """Text-to-Speech service using Edge TTS (FREE, no API key needed!)"""
    
    def __init__(self):
        self.audio_dir = Path("Data")
        self.audio_dir.mkdir(exist_ok=True)
        
        self.available_voices = {
            'en-CA-LiamNeural': 'Liam (Canadian)',
            'en-AU-WilliamNeural': 'William (Australian)',
            'en-AU-NatashaNeural': 'Natasha (Australian)',
            'en-HK-YanNeural': 'Yan (Hong Kong)',
            'en-KE-ChilembaNeural': 'Chilemba (Kenyan)'
        }
        
        if not EDGE_TTS_AVAILABLE:
            logging.error("edge-tts not installed")
    
    async def _generate_audio(self, text, voice_name):
        """Generate audio file using Edge TTS"""
        try:
            communicate = edge_tts.Communicate(text, voice=voice_name)
            
            audio_path = self.audio_dir / f"tts_{hash(text) % 10000000}.mp3"
            
            # Remove existing file
            if audio_path.exists():
                audio_path.unlink()
            
            await communicate.save(str(audio_path))
            
            return str(audio_path)
            
        except Exception as e:
            logging.error(f"Edge TTS generation error: {e}")
            return None
    
    def _estimate_word_boundaries(self, text):
        """
        Estimate word boundaries based on average speech rate
        Edge TTS doesn't provide exact boundaries, so we estimate
        Average speaking rate: ~150 words per minute (~2.5 words/second)
        """
        words = text.split()
        boundaries = []
        
        # Average time per word in milliseconds (150 wpm = 400ms per word)
        avg_word_duration = 400
        current_time = 0
        
        for word in words:
            # Adjust duration based on word length
            word_length = len(word)
            if word_length <= 3:
                duration = 300  # Short words: 300ms
            elif word_length <= 6:
                duration = 400  # Medium words: 400ms
            else:
                duration = 500 + (word_length - 6) * 30  # Longer words
            
            # Add punctuation pauses
            if word.endswith(('.', '!', '?')):
                duration += 300
            elif word.endswith(','):
                duration += 150
            
            boundaries.append({
                'text': word.strip('.,!?;:'),
                'audio_offset': current_time,
                'duration': duration
            })
            
            current_time += duration
        
        return boundaries
    
    def synthesize_to_file(self, text, voice_name='en-CA-LiamNeural'):
        """
        Synthesize text to audio file using Edge TTS
        Returns: tuple (success: bool, filepath: str, word_boundaries: list)
        """
        if not EDGE_TTS_AVAILABLE:
            logging.error("Edge TTS not available")
            return False, None, []
        
        try:
            # Clean text for TTS
            clean_text = text.strip()
            if not clean_text:
                return False, None, []
            
            # Generate audio file
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            audio_path = loop.run_until_complete(
                self._generate_audio(clean_text, voice_name)
            )
            loop.close()
            
            if not audio_path:
                return False, None, []
            
            # Estimate word boundaries
            word_boundaries = self._estimate_word_boundaries(clean_text)
            
            logging.info(f"Edge TTS: Generated audio with {len(word_boundaries)} words")
            
            return True, audio_path, word_boundaries
            
        except Exception as e:
            logging.error(f"TTS synthesis error: {e}")
            return False, None, []
    
    def get_available_voices(self):
        """Return dictionary of available voice names"""
        return self.available_voices
    
    def is_available(self):
        """Check if TTS service is available"""
        return EDGE_TTS_AVAILABLE


# Singleton instance
_tts_service = None

def get_tts_service():
    """Get or create TTS service instance"""
    global _tts_service
    if _tts_service is None:
        _tts_service = TTSService()
    return _tts_service