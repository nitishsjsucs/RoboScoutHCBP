import { useState, useEffect, useRef, useCallback } from 'react';
import { Platform, PermissionsAndroid } from 'react-native';
import { RTCPeerConnection, mediaDevices, RTCIceCandidate, RTCSessionDescription, MediaStream } from 'react-native-webrtc';
// @ts-ignore
import { SignalingClient, Role } from 'amazon-kinesis-video-streams-webrtc';
import { LanSignalingClient } from '../services/webrtc/LanSignalingClient';
import AWS from 'aws-sdk';

export type StreamingMode = 'auto' | 'lan' | 'wan';

interface StreamingConfig {
  lanIp: string;
  channelArn: string;
  region: string;
  accessKeyId: string;
  secretAccessKey: string;
  channelEndpoint?: string; // WSS endpoint for KVS
  cameraFacing?: 'user' | 'environment';
}

export const useStreamingController = (config: StreamingConfig) => {
  const [localStream, setLocalStream] = useState<MediaStream | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [activeMode, setActiveMode] = useState<'lan' | 'wan' | null>(null);
  const [status, setStatus] = useState<string>('idle');

  const peerConnection = useRef<RTCPeerConnection | null>(null);
  const signalingClient = useRef<LanSignalingClient | SignalingClient | null>(null);
  const currentRemoteClientId = useRef<string | null>(null);
  const isIntentionalStop = useRef<boolean>(false);
  const reconnectTimeout = useRef<ReturnType<typeof setTimeout> | null>(null);
  const activeModeRef = useRef<StreamingMode | null>(null);
  const startStreamingRef = useRef<((mode?: StreamingMode) => Promise<void>) | null>(null);

  const stopStreamingInternal = useCallback((keepMedia: boolean = false) => {
    if (reconnectTimeout.current) {
      clearTimeout(reconnectTimeout.current);
      reconnectTimeout.current = null;
    }

    if (peerConnection.current) {
      peerConnection.current.close();
      peerConnection.current = null;
    }
    if (signalingClient.current) {
      signalingClient.current.close();
      signalingClient.current = null;
    }
    
    if (!keepMedia && localStream) {
      localStream.getTracks().forEach(track => track.stop());
      setLocalStream(null);
    }
    
    if (!keepMedia) {
        setIsStreaming(false);
        setStatus('idle');
    } else {
        setStatus('reconnecting');
    }
  }, [localStream]);

  const stopStreaming = useCallback(() => {
    isIntentionalStop.current = true;
    stopStreamingInternal(false);
    setActiveMode(null);
    activeModeRef.current = null;
  }, [stopStreamingInternal]);

  const handleReconnect = useCallback((mode: StreamingMode) => {
    console.log('🔄 Attempting to reconnect (soft)...');
    // Keep media stream alive for fast reconnection
    stopStreamingInternal(true);
    
    // Wait a bit before reconnecting to allow cleanup and network to settle
    reconnectTimeout.current = setTimeout(() => {
        console.log('🔄 Reconnecting now...');
        if (startStreamingRef.current) {
            startStreamingRef.current(mode);
        }
    }, 2000);
  }, [stopStreamingInternal]);

  const fetchChannelEndpoint = async () => {
    // NOTE: We always need to fetch fresh endpoints to get the HTTPS endpoint for ICE config
    // if (config.channelEndpoint) return config.channelEndpoint;

    try {
      console.log('Fetching KVS Channel Endpoints...');
      const kinesisVideo = new AWS.KinesisVideo({
        region: config.region,
        accessKeyId: config.accessKeyId,
        secretAccessKey: config.secretAccessKey,
      });

      const response = await kinesisVideo.getSignalingChannelEndpoint({
        ChannelARN: config.channelArn,
        SingleMasterChannelEndpointConfiguration: {
          Protocols: ['WSS', 'HTTPS'],
          Role: 'MASTER',
        },
      }).promise();

      const endpointsByProtocol = response.ResourceEndpointList?.reduce((endpoints: any, endpoint: any) => {
        endpoints[endpoint.Protocol] = endpoint.ResourceEndpoint;
        return endpoints;
      }, {});

      if (!endpointsByProtocol?.WSS || !endpointsByProtocol?.HTTPS) {
        throw new Error('Failed to get necessary endpoints');
      }
      
      console.log('Fetched Endpoints:', endpointsByProtocol);
      return endpointsByProtocol;
    } catch (error) {
      console.error('Error fetching channel endpoint:', error);
      throw error;
    }
  };

  const fetchIceServers = async (httpsEndpoint: string) => {
    try {
      console.log('Fetching ICE Server Config...');
      const kinesisVideoSignalingChannels = new AWS.KinesisVideoSignalingChannels({
        region: config.region,
        accessKeyId: config.accessKeyId,
        secretAccessKey: config.secretAccessKey,
        endpoint: httpsEndpoint,
      });

      const response = await kinesisVideoSignalingChannels.getIceServerConfig({
        ChannelARN: config.channelArn,
      }).promise();

      const iceServers: any[] = [
        { urls: `stun:stun.kinesisvideo.${config.region}.amazonaws.com:443` }
      ];

      if (response.IceServerList) {
          response.IceServerList.forEach((iceServer: any) => {
            iceServers.push({
              urls: iceServer.Uris,
              username: iceServer.Username,
              credential: iceServer.Password,
            });
          });
      }

      console.log('Fetched ICE Servers:', iceServers.length);
      return iceServers;
    } catch (error) {
      console.error('Error fetching ICE servers:', error);
      // Fallback to google stun if KVS fails, though unlikely to work for complex NATs
      return [{ urls: 'stun:stun.l.google.com:19302' }];
    }
  };

  const startLocalStream = useCallback(async () => {
    try {
      console.log('📹 Requesting camera and microphone permissions...');

      if (Platform.OS === 'android') {
        const granted = await PermissionsAndroid.requestMultiple([
          PermissionsAndroid.PERMISSIONS.CAMERA,
          PermissionsAndroid.PERMISSIONS.RECORD_AUDIO,
        ]);
        
        if (
          granted[PermissionsAndroid.PERMISSIONS.CAMERA] !== PermissionsAndroid.RESULTS.GRANTED ||
          granted[PermissionsAndroid.PERMISSIONS.RECORD_AUDIO] !== PermissionsAndroid.RESULTS.GRANTED
        ) {
          console.error('❌ Camera or Audio permissions denied');
          setStatus('error-media');
          return null;
        }
        console.log('✅ Android permissions granted');
      }

      const facingMode = config.cameraFacing || 'user';
      console.log(`📹 Starting video with facingMode: ${facingMode}`);

      const stream = await mediaDevices.getUserMedia({
        audio: true,
        video: {
          width: 1280,
          height: 720,
          frameRate: 30,
          facingMode: facingMode,
        },
      });
      console.log('✅ Camera and microphone access granted');
      setLocalStream(stream);
      return stream;
    } catch (error) {
      console.error('❌ Error getting user media:', error);
      console.error('Error details:', JSON.stringify(error, null, 2));
      setStatus('error-media');
      return null;
    }
  }, [config.cameraFacing]);

  const setupPeerConnection = async (stream: MediaStream, iceServers: any[]) => {
    const pc = new RTCPeerConnection({ iceServers });
    peerConnection.current = pc;

    stream.getTracks().forEach(track => {
      pc.addTrack(track, stream);
    });

    // Monitor connection state for reconnection
    // @ts-ignore
    pc.oniceconnectionstatechange = () => {
        console.log('ICE Connection State:', pc.iceConnectionState);
        if (pc.iceConnectionState === 'disconnected' || pc.iceConnectionState === 'failed') {
            if (!isIntentionalStop.current) {
                console.log('❌ Connection lost (ICE), triggering reconnect...');
                handleReconnect((activeModeRef.current || 'auto') as StreamingMode);
            }
        }
    };

    // @ts-ignore
    pc.onicecandidate = (event: any) => {
      if (event.candidate && signalingClient.current) {
        const candidateType = event.candidate.candidate.split(' ')[7]; // Simple parsing
        console.log('Generated ICE candidate:', candidateType, event.candidate.candidate);
        
        // For KVS WAN mode, we MUST specify the recipient ClientID
        if (currentRemoteClientId.current) {
             // @ts-ignore
             signalingClient.current.sendIceCandidate(event.candidate, currentRemoteClientId.current);
        } else {
             // Fallback for LAN mode which might not use ClientID or if it's not set yet
             // @ts-ignore
             signalingClient.current.sendIceCandidate(event.candidate);
        }
      }
    };

    return pc;
  };

  const startStreaming = useCallback(async (mode: StreamingMode = 'auto') => {
    // Reset remote client ID on new stream start
    currentRemoteClientId.current = null;
    isIntentionalStop.current = false;

    try {
      console.log('🚀 START STREAMING CALLED - Mode:', mode);
      setStatus('initializing');
      
      // Reuse existing stream if available (Soft Reconnect)
      let stream = localStream;
      if (!stream) {
          stream = await startLocalStream();
      } else {
          console.log('♻️ Reusing existing local stream');
      }

      if (!stream) {
        console.error('❌ Failed to get local stream, aborting');
        return;
      }
      console.log('✅ Local stream obtained, proceeding with connection...');

      let client: any = null;
      let usedMode: 'lan' | 'wan' = mode === 'wan' ? 'wan' : 'lan';
      let fetchedIceServers: any[] = [];
      let wssEndpoint = config.channelEndpoint || '';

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
        
        // Validate AWS configuration
        if (!config.channelArn || !config.region || !config.accessKeyId || !config.secretAccessKey) {
          console.error('Missing AWS configuration:', {
             hasChannelArn: !!config.channelArn,
             hasRegion: !!config.region,
             hasAccessKey: !!config.accessKeyId,
             hasSecretKey: !!config.secretAccessKey,
          });
          setStatus('error-config');
          return;
        }
        
        console.log('Channel ARN:', config.channelArn);
        console.log('Region:', config.region);
        console.log('Access Key ID:', config.accessKeyId.substring(0, 10) + '...');
        
        // If we don't have a provided endpoint, or if we need ICE servers (which we do for WAN),
        // we should fetch everything fresh.
        try {
            console.log('Fetching channel endpoints and ICE config...');
            const endpoints = await fetchChannelEndpoint();
            wssEndpoint = endpoints.WSS;
            
            // Fetch ICE servers using the HTTPS endpoint
            fetchedIceServers = await fetchIceServers(endpoints.HTTPS);
        } catch (e) {
            console.error('Failed to fetch endpoints/ICE config:', e);
            setStatus('error-config');
            return;
        }
        
        // Initialize KVS Client
        console.log('Creating SignalingClient with endpoint:', wssEndpoint);
        const kvsClient = new SignalingClient({
          role: Role.MASTER,
          channelARN: config.channelArn,
          channelEndpoint: wssEndpoint,
          region: config.region,
          credentials: {
            accessKeyId: config.accessKeyId,
            secretAccessKey: config.secretAccessKey,
          },
        });
        
        // Wait for connection to open before proceeding
        try {
          await new Promise<void>((resolve, reject) => {
            const timeout = setTimeout(() => {
              console.error('KVS connection timed out after 10 seconds');
              reject(new Error('KVS Connection Timeout - Check your AWS credentials and Channel ARN'));
            }, 10000); // 10 second timeout for KVS

            // @ts-ignore
            kvsClient.on('open', () => {
              clearTimeout(timeout);
              console.log('✓ KVS signaling connected successfully');
              resolve();
            });

            // @ts-ignore
            kvsClient.on('error', (err: any) => {
              clearTimeout(timeout);
              console.error('KVS signaling error:', err);
              reject(err);
            });
            
            console.log('Opening KVS connection...');
            kvsClient.open();
          });
        } catch (error) {
          console.error('Failed to connect to KVS:', error);
          setStatus('error-connection');
          return;
        }

        client = kvsClient;
      }

      if (!client) {
          setStatus('error-connection');
          return;
      }

      signalingClient.current = client;
      setActiveMode(usedMode);
      activeModeRef.current = usedMode;
      setIsStreaming(true);
      setStatus('streaming');

      // Determine ICE Servers
      // For LAN: minimal or no ICE servers needed if purely local, but good to have google stun
      // For WAN: Use the fetched KVS ICE servers
      let iceServersToUse = fetchedIceServers;
      
      if (usedMode === 'lan') {
          iceServersToUse = [{ urls: 'stun:stun.l.google.com:19302' }];
      } else if (!iceServersToUse || iceServersToUse.length === 0) {
          console.warn('No ICE servers fetched for WAN, using fallback');
          iceServersToUse = [{ urls: 'stun:stun.l.google.com:19302' }];
      }
      
      console.log(`Using ${iceServersToUse.length} ICE servers`);
      const pc = await setupPeerConnection(stream, iceServersToUse);

    // LAN Mode: Master initiates (sends offer)
    // WAN Mode (KVS): Viewer initiates (sends offer), Master answers
    if (usedMode === 'lan') {
      console.log('Creating SDP offer for LAN...');
      const offer = await pc.createOffer({});
      await pc.setLocalDescription(offer);
      console.log('✓ SDP offer created');
      
      console.log('Sending offer for LAN...');
      // @ts-ignore
      client.sendSdpOffer(pc.localDescription);
    } else {
      console.log('WAN Mode: Waiting for offer from viewer...');
      
      // @ts-ignore
      client.on('open', async () => {
        console.log('Master signaling channel is open and ready for viewers');
      });
    }

    // Handle Signaling Events
    
    const iceCandidateQueue: RTCIceCandidate[] = [];
    let isRemoteDescriptionSet = false;

    // Handle incoming Offer (Standard KVS Flow)
    // @ts-ignore
    client.on('sdpOffer', async (offer: any, remoteClientId: string) => {
      console.log('Received SDP offer from viewer:', remoteClientId);
      
      // Store the remote client ID for sending ICE candidates
      currentRemoteClientId.current = remoteClientId;
      
      try {
        // Ensure offer is a valid RTCSessionDescription
        const sessionDescription = new RTCSessionDescription(offer);
        await pc.setRemoteDescription(sessionDescription);
        isRemoteDescriptionSet = true;
        
        console.log('Creating SDP answer...');
        const answer = await pc.createAnswer();
        if (pc && pc.signalingState !== 'closed') {
            await pc.setLocalDescription(answer);
            
            console.log('Sending SDP answer to:', remoteClientId);
            // @ts-ignore
            client.sendSdpAnswer(pc.localDescription, remoteClientId);
            console.log('✓ Answer sent to viewer');
        }

        // Flush ICE queue AFTER sending answer
        console.log(`Flushing ${iceCandidateQueue.length} queued ICE candidates`);
        for (const candidate of iceCandidateQueue) {
          if (pc && pc.signalingState !== 'closed') {
            try {
                if (candidate && candidate.candidate) {
                    await pc.addIceCandidate(new RTCIceCandidate(candidate));
                }
            } catch (e) {
                console.warn('Failed to add queued ICE candidate:', e);
            }
          }
        }
        iceCandidateQueue.length = 0;

      } catch (err) {
        console.error('Error handling SDP offer:', err);
      }
    });

    // @ts-ignore
    client.on('sdpAnswer', async (answer: any, remoteClientId: string) => {
      console.log('Received SDP answer from viewer:', remoteClientId);
      if (pc && pc.signalingState !== 'closed') {
          await pc.setRemoteDescription(new RTCSessionDescription(answer));
          isRemoteDescriptionSet = true;
          console.log('✓ Remote description set, connection should establish');
      }
    });

    // @ts-ignore
    client.on('iceCandidate', async (candidate: any, remoteClientId: string) => {
      console.log('Received ICE candidate from viewer:', remoteClientId);
      if (!pc || pc.signalingState === 'closed') return;
      
      if (!candidate || !candidate.candidate) {
          console.log('Ignoring empty/null candidate');
          return;
      }

      if (isRemoteDescriptionSet) {
          try {
            await pc.addIceCandidate(new RTCIceCandidate(candidate));
          } catch (e) {
            console.warn('Failed to add ICE candidate:', e);
          }
      } else {
          console.log('Queueing ICE candidate (remote description not set)');
          iceCandidateQueue.push(candidate);
      }
    });

    // @ts-ignore
    client.on('close', () => {
      console.log('Signaling closed');
      if (!isIntentionalStop.current) {
           console.log('❌ Signaling closed unexpectedly, reconnecting...');
           handleReconnect((activeModeRef.current || 'auto') as StreamingMode);
        } else {
           stopStreaming();
        }
    });

    // @ts-ignore
    client.on('error', (e: any) => {
      console.error('Signaling error:', e);
      setStatus('error-signaling');
      if (!isIntentionalStop.current) {
           handleReconnect((activeModeRef.current || 'auto') as StreamingMode);
        }
    });

    } catch (error) {
      console.error('💥 UNEXPECTED ERROR IN START STREAMING:', error);
      console.error('Error stack:', error instanceof Error ? error.stack : 'No stack trace');
      setStatus('error-connection');
    }
  }, [config, startLocalStream, stopStreaming, handleReconnect]);

  // Assign the ref for handleReconnect to use
  useEffect(() => {
    startStreamingRef.current = startStreaming;
  }, [startStreaming]);

  return {
    localStream,
    isStreaming,
    activeMode,
    status,
    startStreaming,
    stopStreaming
  };
};
