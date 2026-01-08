#!/usr/bin/env python3
"""Simple SPA server that serves index.html for all routes"""
import http.server
import socketserver
import os

PORT = 3000
DIRECTORY = os.path.dirname(os.path.abspath(__file__))


class SPAHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_GET(self):
        path = self.translate_path(self.path)
        if os.path.exists(path) and not os.path.isdir(path):
            return super().do_GET()
        # Serve index.html for all non-file routes (SPA routing)
        self.path = '/index.html'
        return super().do_GET()


class ReuseAddrTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


if __name__ == '__main__':
    os.chdir(DIRECTORY)
    with ReuseAddrTCPServer(("", PORT), SPAHandler) as httpd:
        print(f"Serving kiosk-ui on port {PORT}")
        httpd.serve_forever()
