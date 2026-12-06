module.exports = {
  '/api/**': {
    target: process.env.HABITFLOW_API_TARGET || 'http://127.0.0.1:8000',
  },
};
