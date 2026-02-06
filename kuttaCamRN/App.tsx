import React, { useState, useEffect } from 'react';
import {
  SafeAreaView,
  StyleSheet,
  View,
  Text,
  TouchableOpacity,
  TextInput,
  Modal,
  ScrollView,
  StatusBar,
} from 'react-native';
import { RTCView } from 'react-native-webrtc';
import Config from 'react-native-config';
import { useStreamingController } from './hooks/useStreamingController';

function App(): React.JSX.Element {
  const [config, setConfig] = useState({
    lanIp: Config.LAN_IP || '192.168.1.x',
    channelArn: Config.AWS_KVS_CHANNEL_ARN || '',
    region: Config.AWS_REGION || 'us-west-2',
    accessKeyId: Config.AWS_ACCESS_KEY_ID || '',
    secretAccessKey: Config.AWS_SECRET_ACCESS_KEY || '',
    channelEndpoint: '',
    cameraFacing: 'user' as 'user' | 'environment'
  });
  const [showSettings, setShowSettings] = useState(false);

  // Debug: Log loaded config on startup
  useEffect(() => {
    console.log('=== KuttaCam Config Loaded ===');
    console.log('Region:', config.region);
    console.log('Channel ARN:', config.channelArn ? config.channelArn.substring(0, 50) + '...' : 'EMPTY');
    console.log('Access Key:', config.accessKeyId ? config.accessKeyId.substring(0, 10) + '...' : 'EMPTY');
    console.log('Has Secret Key:', config.secretAccessKey ? 'YES' : 'NO');
    console.log('==============================');
  }, []);

  const { 
    localStream, 
    isStreaming, 
    activeMode, 
    status, 
    startStreaming, 
    stopStreaming 
  } = useStreamingController(config);

  const handleStart = () => {
    // Use 'wan' for AWS KVS internet streaming
    // Use 'lan' for local network streaming
    // Use 'auto' to try LAN first, then fall back to WAN
    startStreaming('wan');
  };

  const getStatusColor = () => {
    switch (status) {
      case 'streaming': return '#4CAF50'; // Green
      case 'initializing': return '#FFC107'; // Amber
      case 'error-connection': 
      case 'error-lan':
      case 'error-signaling': return '#F44336'; // Red
      default: return '#757575'; // Grey
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar barStyle="light-content" />
      <View style={styles.header}>
        <Text style={styles.headerTitle}>KuttaCam RN</Text>
        <TouchableOpacity onPress={() => setShowSettings(true)} style={styles.settingsButton}>
          <Text style={styles.settingsButtonText}>⚙️</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.videoContainer}>
        {localStream ? (
          <RTCView
            streamURL={localStream.toURL()}
            style={styles.video}
            objectFit="cover"
            mirror={true}
          />
        ) : (
          <View style={styles.placeholderContainer}>
            <Text style={styles.placeholderText}>Camera Preview Unavailable</Text>
            <Text style={styles.subText}>Start stream to initialize camera</Text>
          </View>
        )}
        
        {/* Status Overlay */}
        <View style={styles.statusOverlay}>
           <View style={[styles.statusDot, { backgroundColor: getStatusColor() }]} />
           <Text style={styles.statusText}>
             {status === 'streaming' ? `Live (${activeMode?.toUpperCase()})` : status}
           </Text>
        </View>
      </View>

      <View style={styles.controls}>
        {!isStreaming ? (
          <TouchableOpacity style={[styles.button, styles.startButton]} onPress={handleStart}>
            <Text style={styles.buttonText}>Start Stream</Text>
          </TouchableOpacity>
        ) : (
          <TouchableOpacity style={[styles.button, styles.stopButton]} onPress={stopStreaming}>
             <Text style={styles.buttonText}>Stop Stream</Text>
          </TouchableOpacity>
        )}
      </View>

      <SettingsModal 
        visible={showSettings} 
        onClose={() => setShowSettings(false)}
        config={config}
        setConfig={setConfig}
      />
    </SafeAreaView>
  );
}

function SettingsModal({ visible, onClose, config, setConfig }: any) {
  const handleChange = (key: string, value: string) => {
    setConfig((prev: any) => ({ ...prev, [key]: value }));
  };

  return (
    <Modal visible={visible} animationType="slide" presentationStyle="pageSheet">
      <SafeAreaView style={styles.modalContainer}>
        <View style={styles.modalHeader}>
          <Text style={styles.modalTitle}>Streaming Settings</Text>
          <TouchableOpacity onPress={onClose}>
            <Text style={styles.linkText}>Done</Text>
          </TouchableOpacity>
        </View>
        <ScrollView contentContainerStyle={styles.modalContent}>
          <Text style={styles.sectionTitle}>Camera Settings</Text>
          <View style={styles.segmentedControl}>
            <TouchableOpacity 
                style={[styles.segmentButton, config.cameraFacing === 'user' && styles.segmentActive]}
                onPress={() => handleChange('cameraFacing', 'user')}
            >
                <Text style={[styles.segmentText, config.cameraFacing === 'user' && styles.segmentTextActive]}>Front</Text>
            </TouchableOpacity>
            <TouchableOpacity 
                style={[styles.segmentButton, config.cameraFacing === 'environment' && styles.segmentActive]}
                onPress={() => handleChange('cameraFacing', 'environment')}
            >
                <Text style={[styles.segmentText, config.cameraFacing === 'environment' && styles.segmentTextActive]}>Back</Text>
            </TouchableOpacity>
          </View>

          <Text style={styles.sectionTitle}>LAN Settings</Text>
          <TextInput 
            style={styles.input}
            placeholder="Target PC IP (e.g., 192.168.1.15)"
            placeholderTextColor="#666"
            value={config.lanIp}
            onChangeText={(t) => handleChange('lanIp', t)}
          />

          <Text style={styles.sectionTitle}>AWS KVS Settings</Text>
          <TextInput 
            style={styles.input}
            placeholder="Region (e.g., us-west-2)"
             placeholderTextColor="#666"
            value={config.region}
            onChangeText={(t) => handleChange('region', t)}
          />
          <TextInput 
            style={styles.input}
            placeholder="Access Key ID"
             placeholderTextColor="#666"
            value={config.accessKeyId}
            onChangeText={(t) => handleChange('accessKeyId', t)}
          />
          <TextInput 
             style={styles.input}
             placeholder="Secret Access Key"
             secureTextEntry
              placeholderTextColor="#666"
             value={config.secretAccessKey}
             onChangeText={(t) => handleChange('secretAccessKey', t)}
          />
          <TextInput 
            style={styles.input}
            placeholder="Channel ARN"
             placeholderTextColor="#666"
            value={config.channelArn}
            onChangeText={(t) => handleChange('channelArn', t)}
          />
          <TextInput 
            style={styles.input}
            placeholder="Channel Endpoint (WSS URL)"
             placeholderTextColor="#666"
            value={config.channelEndpoint}
            onChangeText={(t) => handleChange('channelEndpoint', t)}
          />
          <Text style={styles.hintText}>
             Note: Fetch the Channel Endpoint using AWS SDK (GetSignalingChannelEndpoint) before use if not static.
          </Text>
        </ScrollView>
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: 'black',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingTop: 10,
    paddingBottom: 10,
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: 'white',
  },
  settingsButton: {
    padding: 8,
  },
  settingsButtonText: {
    fontSize: 24,
  },
  videoContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#1a1a1a',
    margin: 10,
    borderRadius: 16,
    overflow: 'hidden',
    position: 'relative',
  },
  video: {
    width: '100%',
    height: '100%',
  },
  placeholderContainer: {
    alignItems: 'center',
    gap: 10,
  },
  placeholderText: {
    color: 'white',
    fontSize: 18,
    fontWeight: '600',
  },
  subText: {
    fontSize: 14,
    color: '#888',
  },
  statusOverlay: {
    position: 'absolute',
    top: 15,
    left: 15,
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'rgba(0,0,0,0.6)',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
    gap: 8,
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  statusText: {
    color: 'white',
    fontSize: 12,
    fontWeight: '600',
  },
  controls: {
    padding: 20,
    alignItems: 'center',
  },
  button: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 32,
    paddingVertical: 16,
    borderRadius: 30,
    gap: 10,
    elevation: 5,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.25,
    shadowRadius: 3.84,
  },
  startButton: {
    backgroundColor: '#2196F3',
  },
  stopButton: {
    backgroundColor: '#F44336',
  },
  buttonText: {
    color: 'white',
    fontSize: 18,
    fontWeight: 'bold',
  },
  // Modal Styles
  modalContainer: {
    flex: 1,
    backgroundColor: '#f2f2f7',
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 20,
    borderBottomWidth: 1,
    borderBottomColor: '#e5e5ea',
    backgroundColor: 'white',
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: 'black',
  },
  linkText: {
    color: '#007AFF',
    fontSize: 17,
  },
  modalContent: {
    padding: 20,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    marginTop: 20,
    marginBottom: 10,
    color: '#000',
  },
  input: {
    backgroundColor: 'white',
    padding: 12,
    borderRadius: 10,
    marginBottom: 10,
    fontSize: 16,
    borderWidth: 1,
    borderColor: '#e5e5ea',
    color: '#000',
  },
  segmentedControl: {
    flexDirection: 'row',
    backgroundColor: '#e5e5ea',
    borderRadius: 8,
    padding: 4,
    marginBottom: 15,
  },
  segmentButton: {
    flex: 1,
    paddingVertical: 8,
    alignItems: 'center',
    borderRadius: 6,
  },
  segmentActive: {
    backgroundColor: 'white',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.1,
    shadowRadius: 2,
    elevation: 2,
  },
  segmentText: {
    fontSize: 16,
    color: '#666',
    fontWeight: '500',
  },
  segmentTextActive: {
    color: '#000',
    fontWeight: '600',
  },
  hintText: {
    fontSize: 12,
    color: '#666',
    marginTop: 5,
    fontStyle: 'italic',
  },
});

export default App;
