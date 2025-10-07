from app import app

if __name__ == '__main__':
    print("AI-Cyclone 7.0 is starting...")
    print("Open http://localhost:5000 in your web browser to access the chat interface.")
    print("Press Ctrl+C to stop the server.")
    app.run(host='0.0.0.0', port=5000, debug=True)