import { RTCIceCandidate, RTCSessionDescription } from 'react-native-webrtc';

type SignalingEvent = 'open' | 'close' | 'error' | 'sdpOffer' | 'sdpAnswer' | 'iceCandidate';

export class LanSignalingClient {
  private ws: WebSocket | null = null;
  private url: string;
  private role: 'sender' | 'receiver';
  private listeners: { [key: string]: Function[] } = {};
  private clientId: string;

  constructor(serverIp: string, role: 'sender' | 'receiver' = 'sender', clientId: string = 'local-client') {
    this.url = `ws://${serverIp}:8080`;
    this.role = role;
    this.clientId = clientId;
  }

  on(event: SignalingEvent, fn: Function) {
    if (!this.listeners[event]) {
      this.listeners[event] = [];
    }
    this.listeners[event].push(fn);
  }

  off(event: SignalingEvent, fn: Function) {
    if (!this.listeners[event]) return;
    this.listeners[event] = this.listeners[event].filter(l => l !== fn);
  }

  private emit(event: SignalingEvent, ...args: any[]) {
    this.listeners[event]?.forEach(fn => fn(...args));
  }

  open() {
    console.log(`Connecting to LAN Signaling Server at ${this.url}`);
    try {
      this.ws = new WebSocket(this.url);

      this.ws.onopen = () => {
        console.log('Connected to LAN Signaling Server');
        this.ws?.send(JSON.stringify({ type: 'register', role: this.role, clientId: this.clientId }));
        this.emit('open');
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data as string);
          this.handleMessage(data);
        } catch (e) {
          console.error('Error parsing LAN signaling message:', e);
        }
      };

      this.ws.onerror = (error) => {
        console.error('LAN Signaling WebSocket error:', error);
        this.emit('error', error);
      };

      this.ws.onclose = () => {
        console.log('LAN Signaling WebSocket closed');
        this.emit('close');
      };
    } catch (e) {
      console.error('Error creating WebSocket:', e);
      this.emit('error', e);
    }
  }

  close() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  private handleMessage(message: any) {
    switch (message.type) {
      case 'offer':
        if (this.role === 'receiver') { // Only receivers get offers typically, but varies by flow
           // Construct RTCSessionDescription if needed, or pass raw
           const offer = new RTCSessionDescription(message.sdp);
           this.emit('sdpOffer', offer, message.senderClientId);
        }
        break;
      case 'answer':
        const answer = new RTCSessionDescription(message.sdp);
        this.emit('sdpAnswer', answer, message.senderClientId);
        break;
      case 'candidate':
        const candidate = new RTCIceCandidate(message.candidate);
        this.emit('iceCandidate', candidate, message.senderClientId);
        break;
      case 'error':
        this.emit('error', new Error(message.message));
        break;
      default:
        console.log('Unknown message type:', message.type);
    }
  }

  sendSdpOffer(sdpOffer: RTCSessionDescription, recipientClientId?: string) {
    this.sendMessage({
      type: 'offer',
      sdp: sdpOffer,
      recipientClientId
    });
  }

  sendSdpAnswer(sdpAnswer: RTCSessionDescription, recipientClientId?: string) {
    this.sendMessage({
      type: 'answer',
      sdp: sdpAnswer,
      recipientClientId
    });
  }

  sendIceCandidate(iceCandidate: RTCIceCandidate, recipientClientId?: string) {
    this.sendMessage({
      type: 'candidate',
      candidate: iceCandidate,
      recipientClientId
    });
  }

  private sendMessage(message: any) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    } else {
      console.warn('Cannot send message, WebSocket not open');
    }
  }
}
