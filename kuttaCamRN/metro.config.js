const { getDefaultConfig, mergeConfig } = require('@react-native/metro-config');

/**
 * Metro configuration
 * https://reactnative.dev/docs/metro
 *
 * @type {import('@react-native/metro-config').MetroConfig}
 */
const config = {
  resolver: {
    extraNodeModules: {
      events: require.resolve('events'),
      stream: require.resolve('stream-browserify'),
      crypto: require.resolve('react-native-crypto'),
      fs: require.resolve('react-native-level-fs'),
      path: require.resolve('path-browserify'),
      process: require.resolve('process/browser'),
      http: require.resolve('stream-http'),
      https: require.resolve('https-browserify'),
      url: require.resolve('url'),
      net: require.resolve('./mock-module.js'),
      tls: require.resolve('./mock-module.js'),
      zlib: require.resolve('browserify-zlib'),
      util: require.resolve('util'),
      assert: require.resolve('assert'),
      buffer: require.resolve('buffer'),
      dgram: require.resolve('./mock-module.js'),
      dns: require.resolve('./mock-module.js'),
    },
  },
};

module.exports = mergeConfig(getDefaultConfig(__dirname), config);
