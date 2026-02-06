import { useState, useEffect, useRef, useCallback } from 'react';
import { RTCPeerConnection, mediaDevices, RTCIceCandidate, RTCSessionDescription, MediaStream } from 'react-native-webrtc';
// @ts-ignore
import { SignalingClient, Role } from 'amazon-kinesis-video-streams-webrtc';
import { LanSignalingClient } from '../services/webrtc/LanSignalingClient';
// import AWS from 'aws-sdk'; // Ensure aws-sdk is installed for KVS endpoint resolution

export type StreamingMode = 'auto' | 'lan' | 'wan';

interface StreamingConfig {
  lanIp: string;
  channelArn: string;
  region: string;
  accessKeyId: string;
  secretAccessKey: string;
  channelEndpoint?: string; // WSS endpoint for KVS
}

export const useStreamingController = (config: StreamingConfig) => {
  const [localStream, setLocalStream] = useState<MediaStream | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [activeMode, setActiveMode] = useState<'lan' | 'wan' | null>(null);
  const [status, setStatus] = useState<string>('idle');

  const peerConnection = useRef<RTCPeerConnection | null>(null);
  const signalingClient = useRef<LanSignalingClient | SignalingClient | null>(null);

  const startLocalStream = useCallback(async () => {
    try {
      const stream = await mediaDevices.getUserMedia({
        audio: true,
        video: {
          width: 1280,
          height: 720,
          frameRate: 30,
          facingMode: 'environment',
        },
      });
      setLocalStream(stream);
      return stream;
    } catch (error) {
      console.error('Error getting user media:', error);
      setStatus('error-media');
      return null;
    }
  }, []);

  const stopStreaming = useCallback(() => {
    if (peerConnection.current) {
      peerConnection.current.close();
      peerConnection.current = null;
    }
    if (signalingClient.current) {
      signalingClient.current.close();
      signalingClient.current = null;
    }
    if (localStream) {
      localStream.getTracks().forEach(track => track.stop());
      setLocalStream(null);
    }
    setIsStreaming(false);
    setActiveMode(null);
    setStatus('idle');
  }, [localStream]);

  const setupPeerConnection = async (stream: MediaStream, iceServers: any[]) => {
    const pc = new RTCPeerConnection({ iceServers });
    peerConnection.current = pc;

    stream.getTracks().forEach(track => {
      pc.addTrack(track, stream);
    });

    pc.addEventListener('icecandidate', ({ candidate }) => {
      if (candidate && signalingClient.current) {
        signalingClient.current.sendIceCandidate(candidate);
      }
    });

    return pc;
  };

  const startStreaming = useCallback(async (mode: StreamingMode = 'auto') => {
    setStatus('initializing');
    const stream = await startLocalStream();
    if (!stream) return;

    let client: LanSignalingClient | SignalingClient | null = null;
    let usedMode: 'lan' | 'wan' = 'lan';

    if (mode === 'lan' || mode === 'auto') {
      console.log('Attempting LAN connection...');
      try {
        // Try LAN
        const lanClient = new LanSignalingClient(config.lanIp, 'sender');
        
        // Simple timeout promise
        await new Promise<void>((resolve, reject) => {
          const timeout = setTimeout(() => {
             lanClient.close();
             reject(new Error('LAN Connection Timeout'));
          }, 2000);

          lanClient.on('open', () => {
            clearTimeout(timeout);
            resolve();
          });

          lanClient.on('error', (err: any) => {
             clearTimeout(timeout);
             // Don't close here, let the catch handle it or the caller
             reject(err);
          });
          
          lanClient.open();
        });

        client = lanClient;
        usedMode = 'lan';
        console.log('Connected via LAN');
      } catch (e) {
        console.warn('LAN connection failed:', e);
        if (mode === 'lan') {
          setStatus('error-lan');
          return;
        }
        // If auto, fall through to WAN
        usedMode = 'wan';
      }
    }

    if (usedMode === 'wan') {
      console.log('Attempting WAN (KVS) connection...');
      if (!config.channelEndpoint) {
         console.error('Missing KVS Channel Endpoint');
         setStatus('error-config');
         return;
      }
      
      // Initialize KVS Client
      // Note: ICE servers usually come from KVS API
      const kvsClient = new SignalingClient({
        role: Role.MASTER,
        channelARN: config.channelArn,
        channelEndpoint: config.channelEndpoint,
        region: config.region,
        credentials: {
          accessKeyId: config.accessKeyId,
          secretAccessKey: config.secretAccessKey,
        },
        // clientId removed: Master should not have a clientId
      });
      
      // Wait for connection to open before proceeding
      await new Promise<void>((resolve, reject) => {
        const timeout = setTimeout(() => {
          reject(new Error('KVS Connection Timeout'));
        }, 10000); // 10 second timeout for KVS

        kvsClient.on('open', () => {
          clearTimeout(timeout);
          console.log('KVS signaling connected');
          resolve();
        });

        kvsClient.on('error', (err: any) => {
          clearTimeout(timeout);
          reject(err);
        });
        
        kvsClient.open();
      });

      client = kvsClient;
    }

    if (!client) {
        setStatus('error-connection');
        return;
    }

    signalingClient.current = client;
    setActiveMode(usedMode);
    setIsStreaming(true);
    setStatus('streaming');

    // Determine ICE Servers
    // For LAN: minimal or no ICE servers needed if purely local, but good to have google stun
    // For WAN: Need KVS STUN/TURN. This usually requires an async API call to AWS.
    // For simplicity here, I'm using a default STUN.
    const iceServers = [{ urls: 'stun:stun.l.google.com:19302' }];
    
    const pc = await setupPeerConnection(stream, iceServers);

    // Handle Signaling Events
    client.on('sdpAnswer', async (answer: RTCSessionDescription) => {
      await pc.setRemoteDescription(answer);
    });

    client.on('iceCandidate', (candidate: RTCIceCandidate) => {
      pc.addIceCandidate(candidate);
    });

    client.on('close', () => {
      console.log('Signaling closed');
      stopStreaming();
    });

    client.on('error', (e: any) => {
      console.error('Signaling error', e);
      setStatus('error-signaling');
    });

    // Create Offer
    const offer = await pc.createOffer({});
    await pc.setLocalDescription(offer);
    client.sendSdpOffer(pc.localDescription!);

  }, [config, startLocalStream, stopStreaming]);

  return {
    localStream,
    isStreaming,
    activeMode,
    status,
    startStreaming,
    stopStreaming
  };
};
