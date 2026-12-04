import type { NextConfig } from 'next';
const config: NextConfig = {
  agentRules: false,
  allowedDevOrigins: ['127.0.0.1', ...(process.env.DEV_ALLOWED_ORIGINS || '').split(',').filter(Boolean)],
  experimental: { agentUpgrade: false },
};
export default config;
