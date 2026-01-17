/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  swcMinify: true,
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://localhost:3000/api/:path*', // Backend API
      },
      {
        source: '/ws/:path*',
        destination: 'http://localhost:3000/ws/:path*', // WebSocket
      }
    ]
  },
  // Disable image optimization for desktop app
  images: {
    unoptimized: true
  },
  // Output static files for desktop packaging
  output: 'standalone',
  // Disable telemetry for privacy
  telemetry: false,
}

module.exports = nextConfig