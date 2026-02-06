module.exports = {
  presets: ['module:@react-native/babel-preset'],
  plugins: [
    [
      'module-resolver',
      {
        alias: {
          crypto: 'react-native-crypto',
          stream: 'stream-browserify',
          events: 'events',
          http: 'stream-http',
          https: 'https-browserify',
          fs: 'react-native-level-fs',
          path: 'path-browserify',
          process: 'process/browser',
          url: 'url',
          net: './mock-module.js',
          tls: './mock-module.js',
          zlib: 'browserify-zlib',
          util: 'util',
          assert: 'assert',
          buffer: 'buffer',
          dgram: './mock-module.js',
          dns: './mock-module.js',
        },
      },
    ],
  ],
};
