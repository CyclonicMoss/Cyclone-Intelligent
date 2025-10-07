import os
import uuid
from datetime import datetime
from flask import render_template, request, jsonify, session, redirect, url_for
from werkzeug.utils import secure_filename
from app import app, db
from models import Conversation, UserSettings, LearningData, UserProfile
from ai_services import AIServices
import logging

# Initialize AI services
ai_services = AIServices()

def ensure_db_tables():
    """Ensure database tables exist before using them"""
    try:
        db.create_all()
    except Exception as e:
        logging.error(f"Error creating database tables: {e}")

@app.route('/')
def index():
    # Ensure database tables exist
    ensure_db_tables()
    
    # Generate session ID if not exists
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
    
    # Get or create user settings
    try:
        settings = UserSettings.query.filter_by(session_id=session['session_id']).first()
        if not settings:
            settings = UserSettings(session_id=session['session_id'])
            db.session.add(settings)
            db.session.commit()
    except Exception as e:
        logging.error(f"Database error in index: {e}")
        settings = None
    
    # Get or create user profile with personal information
    try:
        profile = UserProfile.query.filter_by(session_id=session['session_id']).first()
        if not profile:
            profile = UserProfile(
                session_id=session['session_id'],
                username='Nazeeh',
                full_name='Nazeeh bin yassar',
                input_language='en',
                assistant_voice='en-CA-LiamNeural'
            )
            db.session.add(profile)
            db.session.commit()
    except Exception as e:
        logging.error(f"Error creating profile: {e}")
        db.session.rollback()
    
    return render_template('index.html', settings=settings)

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        mode = data.get('mode', 'chat')
        
        if not user_message:
            return jsonify({'error': 'Message is required'}), 400
        
        session_id = session.get('session_id', str(uuid.uuid4()))
        
        # Process message based on mode
        if mode == 'chat':
            ai_response = ai_services.chat_response(user_message, session_id)
        elif mode == 'search':
            ai_response = ai_services.search_response(user_message)
        elif mode == 'code':
            ai_response = ai_services.code_response(user_message)
        elif mode == 'math':
            ai_response = ai_services.math_response(user_message)
        elif mode == 'assistant':
            ai_response = ai_services.assistant_response(user_message, session_id)
        elif mode == 'voice':
            ai_response = ai_services.voice_response(user_message, session_id)
        else:
            ai_response = "I'm not sure how to handle that mode yet. Please try chat mode."
        
        # Ensure response is properly encoded
        if isinstance(ai_response, str):
            ai_response = ai_response.encode('utf-8', errors='replace').decode('utf-8')
        
        # Save conversation to database with proper encoding
        try:
            conversation = Conversation(
                session_id=session_id,
                mode=mode,
                user_message=user_message.encode('utf-8', errors='replace').decode('utf-8'),
                ai_response=ai_response.encode('utf-8', errors='replace').decode('utf-8')
            )
            db.session.add(conversation)
            db.session.commit()
        except Exception as db_error:
            logging.error(f"Database error: {db_error}")
            db.session.rollback()
        
        return jsonify({
            'response': ai_response,
            'mode': mode,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logging.error(f"Error in chat endpoint: {str(e)}")
        return jsonify({'error': 'An error occurred processing your request'}), 500

@app.route('/api/history')
def get_history():
    try:
        session_id = session.get('session_id')
        if not session_id:
            return jsonify([])
        
        conversations = Conversation.query.filter_by(session_id=session_id)\
            .order_by(Conversation.timestamp.desc()).limit(50).all()
        
        return jsonify([conv.to_dict() for conv in conversations])
        
    except Exception as e:
        logging.error(f"Error getting history: {str(e)}")
        return jsonify({'error': 'Failed to load history'}), 500

@app.route('/api/settings', methods=['GET', 'POST'])
def settings():
    try:
        session_id = session.get('session_id')
        if not session_id:
            return jsonify({'error': 'No session found'}), 400
        
        if request.method == 'GET':
            settings = UserSettings.query.filter_by(session_id=session_id).first()
            if not settings:
                settings = UserSettings(session_id=session_id)
                db.session.add(settings)
                db.session.commit()
            
            return jsonify({
                'theme': settings.theme,
                'voice_enabled': settings.voice_enabled
            })
        
        elif request.method == 'POST':
            data = request.get_json()
            settings = UserSettings.query.filter_by(session_id=session_id).first()
            
            if not settings:
                settings = UserSettings(session_id=session_id)
                db.session.add(settings)
            
            if 'theme' in data:
                settings.theme = data['theme']
            if 'voice_enabled' in data:
                settings.voice_enabled = data['voice_enabled']
            
            db.session.commit()
            
            return jsonify({'success': True})
            
    except Exception as e:
        logging.error(f"Error in settings endpoint: {str(e)}")
        return jsonify({'error': 'Failed to handle settings'}), 500

@app.route('/api/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Process the file based on its type
            result = ai_services.process_file(filepath, filename)
            
            return jsonify({
                'success': True,
                'filename': filename,
                'result': result
            })
            
    except Exception as e:
        logging.error(f"Error uploading file: {str(e)}")
        return jsonify({'error': 'Failed to upload file'}), 500

@app.route('/api/learn', methods=['POST'])
def learn():
    try:
        data = request.get_json()
        key = data.get('key', '').strip()
        value = data.get('value', '').strip()
        
        if not key or not value:
            return jsonify({'error': 'Key and value are required'}), 400
        
        session_id = session.get('session_id')
        
        # Check if this key already exists for this session
        existing = LearningData.query.filter_by(session_id=session_id, key=key).first()
        if existing:
            existing.value = value
        else:
            learning_data = LearningData(session_id=session_id, key=key, value=value)
            db.session.add(learning_data)
        
        db.session.commit()
        
        return jsonify({'success': True, 'message': f'I have learned that {key} is {value}'})
        
    except Exception as e:
        logging.error(f"Error in learn endpoint: {str(e)}")
        return jsonify({'error': 'Failed to save learning data'}), 500

@app.route('/api/clear-history', methods=['POST'])
def clear_history():
    try:
        session_id = session.get('session_id')
        if session_id:
            Conversation.query.filter_by(session_id=session_id).delete()
            db.session.commit()
        
        return jsonify({'success': True})
        
    except Exception as e:
        logging.error(f"Error clearing history: {str(e)}")
        return jsonify({'error': 'Failed to clear history'}), 500

@app.route('/api/profile', methods=['GET'])
def get_profile():
    try:
        session_id = session.get('session_id')
        if not session_id:
            return jsonify({'error': 'No session'}), 400
        
        profile = UserProfile.query.filter_by(session_id=session_id).first()
        if profile:
            return jsonify(profile.to_dict())
        else:
            return jsonify({'error': 'Profile not found'}), 404
        
    except Exception as e:
        logging.error(f"Error getting profile: {str(e)}")
        return jsonify({'error': 'Failed to get profile'}), 500
