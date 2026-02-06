import React, { useState } from 'react';
import { StyleSheet, View, TouchableOpacity, Text, TextInput, Modal, SafeAreaView, ScrollView } from 'react-native';
import { RTCView } from 'react-native-webrtc';
import { useStreamingController } from '../../hooks/useStreamingController';
import { ThemedText } from '@/components/themed-text';
import { Ionicons } from '@expo/vector-icons';

export default function HomeScreen() {
  const [config, setConfig] = useState({
    lanIp: '192.168.1.x',
    channelArn: '',
    region: 'us-west-2',
    accessKeyId: '',
    secretAccessKey: '',
    channelEndpoint: ''
  });
  const [showSettings, setShowSettings] = useState(false);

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
      <View style={styles.header}>
        <ThemedText type="title">KuttaCam</ThemedText>
        <TouchableOpacity onPress={() => setShowSettings(true)} style={styles.settingsButton}>
          <Ionicons name="settings-outline" size={24} color="white" />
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
            <ThemedText>Camera Preview Unavailable</ThemedText>
            <ThemedText style={styles.subText}>Start stream to initialize camera</ThemedText>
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
            <Ionicons name="videocam" size={24} color="white" />
            <Text style={styles.buttonText}>Start Stream</Text>
          </TouchableOpacity>
        ) : (
          <TouchableOpacity style={[styles.button, styles.stopButton]} onPress={stopStreaming}>
             <Ionicons name="stop" size={24} color="white" />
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
          <ThemedText type="title">Streaming Settings</ThemedText>
          <TouchableOpacity onPress={onClose}>
            <ThemedText type="link">Done</ThemedText>
          </TouchableOpacity>
        </View>
        <ScrollView contentContainerStyle={styles.modalContent}>
          <ThemedText type="subtitle" style={styles.sectionTitle}>LAN Settings</ThemedText>
          <TextInput 
            style={styles.input}
            placeholder="Target PC IP (e.g., 192.168.1.15)"
            placeholderTextColor="#666"
            value={config.lanIp}
            onChangeText={(t) => handleChange('lanIp', t)}
          />

          <ThemedText type="subtitle" style={styles.sectionTitle}>AWS KVS Settings</ThemedText>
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
          <ThemedText style={styles.hintText}>
             Note: Fetch the Channel Endpoint using AWS SDK (GetSignalingChannelEndpoint) before use if not static.
          </ThemedText>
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
  settingsButton: {
    padding: 8,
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
  modalContent: {
    padding: 20,
  },
  sectionTitle: {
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
  hintText: {
    fontSize: 12,
    color: '#666',
    marginTop: 5,
    fontStyle: 'italic',
  },
});
