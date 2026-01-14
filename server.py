#!/usr/bin/env python3
"""
Simple HTTP server to serve the frontend files
Run this from the frontend directory: python3 server.py
"""
import http.server
import socketserver
import os
import webbrowser
from pathlib import Path

PORT = 8000
DIRECTORY = Path(__file__).parent

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIRECTORY), **kwargs)
    
    def end_headers(self):
        # Add CORS headers
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

def main():
    os.chdir(DIRECTORY)
    
    with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
        url = f"http://localhost:{PORT}/index.html"
        print(f"\n{'='*60}")
        print(f"Frontend server running!")
        print(f"{'='*60}")
        print(f"Open your browser and visit:")
        print(f"  {url}")
        print(f"\nOr visit:")
        print(f"  http://localhost:{PORT}/Home Page.html")
        print(f"\nPress CTRL+C to stop the server")
        print(f"{'='*60}\n")
        
        # Try to open browser automatically
        try:
            webbrowser.open(url)
        except:
            pass
        
        httpd.serve_forever()

if __name__ == "__main__":
    main()
