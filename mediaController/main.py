#!/usr/bin/env python3
"""
macOS Media Controller - Fake Media Player for Custom Actions

This script registers as a media player with macOS's Now Playing Center,
allowing you to intercept media key events (play/pause, next/previous track, etc.)
and execute custom actions.

Requirements:
    pip install pyobjc-framework-MediaPlayer pyobjc-framework-Cocoa

Usage:
    python main.py
"""

import objc
from Foundation import NSObject, NSRunLoop, NSDate
from MediaPlayer import (
    MPRemoteCommandCenter,
    MPNowPlayingInfoCenter,
    MPNowPlayingInfoPropertyElapsedPlaybackTime,
    MPNowPlayingInfoPropertyPlaybackRate,
    MPNowPlayingInfoPropertyMediaType,
    MPMediaItemPropertyTitle,
    MPMediaItemPropertyArtist,
    MPMediaItemPropertyAlbumTitle,
    MPMediaItemPropertyPlaybackDuration,
)

# Media type constants
MPNowPlayingInfoMediaTypeNone = 0
MPNowPlayingInfoMediaTypeAudio = 1  # Music - shows next/previous track
MPNowPlayingInfoMediaTypeVideo = 2
MPNowPlayingInfoMediaTypeAudioBook = 3  # Shows skip forward/back
from AppKit import NSApplication, NSApp


class MediaController:
    """Handles media remote commands and triggers custom actions."""
    
    def __init__(self):
        self.is_playing = True  # Start as "playing" so it shows in Now Playing
        self.current_position = 0.0
        self.duration = 300.0  # 5 minutes fake track
        
        self._setup_remote_commands()
        self._setup_now_playing_info()  # Set up info AFTER commands are registered
    
    def _setup_now_playing_info(self):
        """Set up the Now Playing info displayed in Control Center."""
        info_center = MPNowPlayingInfoCenter.defaultCenter()
        
        now_playing_info = {
            MPMediaItemPropertyTitle: "Media Controller",
            MPMediaItemPropertyArtist: "Custom Actions",
            MPMediaItemPropertyAlbumTitle: "Kutta",
            MPMediaItemPropertyPlaybackDuration: self.duration,
            MPNowPlayingInfoPropertyElapsedPlaybackTime: self.current_position,
            MPNowPlayingInfoPropertyPlaybackRate: 1.0,  # Must be 1.0 to appear as "playing"
            MPNowPlayingInfoPropertyMediaType: MPNowPlayingInfoMediaTypeAudio,  # Music type = track buttons
        }
        
        info_center.setNowPlayingInfo_(now_playing_info)
        
        # Set playback state to playing
        info_center.setPlaybackState_(1)  # MPNowPlayingPlaybackStatePlaying = 1
        
        print("📻 Now Playing info registered (state: playing)")
    
    def _setup_remote_commands(self):
        """Register handlers for media remote commands."""
        command_center = MPRemoteCommandCenter.sharedCommandCenter()
        
        # Play command
        command_center.playCommand().setEnabled_(True)
        command_center.playCommand().addTargetWithHandler_(self._handle_play)
        
        # Pause command
        command_center.pauseCommand().setEnabled_(True)
        command_center.pauseCommand().addTargetWithHandler_(self._handle_pause)
        
        # Toggle play/pause command
        command_center.togglePlayPauseCommand().setEnabled_(True)
        command_center.togglePlayPauseCommand().addTargetWithHandler_(self._handle_toggle_play_pause)
        
        # Next track command
        command_center.nextTrackCommand().setEnabled_(True)
        command_center.nextTrackCommand().addTargetWithHandler_(self._handle_next_track)
        
        # Previous track command
        command_center.previousTrackCommand().setEnabled_(True)
        command_center.previousTrackCommand().addTargetWithHandler_(self._handle_previous_track)
        
        # Stop command
        command_center.stopCommand().setEnabled_(True)
        command_center.stopCommand().addTargetWithHandler_(self._handle_stop)
        
        # Skip forward command - DISABLED to show track buttons instead
        # Enable these if you want podcast-style skip buttons (+15s/-15s)
        skip_fwd = command_center.skipForwardCommand()
        skip_fwd.setEnabled_(False)  # Disabled = track buttons shown
        # skip_fwd.setPreferredIntervals_([15.0])
        # skip_fwd.addTargetWithHandler_(self._handle_skip_forward)
        
        # Skip backward command - DISABLED to show track buttons instead
        skip_back = command_center.skipBackwardCommand()
        skip_back.setEnabled_(False)  # Disabled = track buttons shown
        # skip_back.setPreferredIntervals_([15.0])
        # skip_back.addTargetWithHandler_(self._handle_skip_backward)
        
        # Seek forward (hold forward)
        command_center.seekForwardCommand().setEnabled_(True)
        command_center.seekForwardCommand().addTargetWithHandler_(self._handle_seek_forward)
        
        # Seek backward (hold backward)
        command_center.seekBackwardCommand().setEnabled_(True)
        command_center.seekBackwardCommand().addTargetWithHandler_(self._handle_seek_backward)
        
        # Change playback position (scrubbing)
        command_center.changePlaybackPositionCommand().setEnabled_(True)
        command_center.changePlaybackPositionCommand().addTargetWithHandler_(self._handle_change_position)
        
        # Like command
        command_center.likeCommand().setEnabled_(True)
        command_center.likeCommand().addTargetWithHandler_(self._handle_like)
        
        # Dislike command
        command_center.dislikeCommand().setEnabled_(True)
        command_center.dislikeCommand().addTargetWithHandler_(self._handle_dislike)
        
        # Bookmark command
        command_center.bookmarkCommand().setEnabled_(True)
        command_center.bookmarkCommand().addTargetWithHandler_(self._handle_bookmark)
        
        print("🎮 Remote commands registered (track mode: next/prev buttons)")
    
    def _update_playback_state(self):
        """Update the Now Playing info with current playback state."""
        info_center = MPNowPlayingInfoCenter.defaultCenter()
        current_info = dict(info_center.nowPlayingInfo() or {})
        
        current_info[MPNowPlayingInfoPropertyElapsedPlaybackTime] = self.current_position
        current_info[MPNowPlayingInfoPropertyPlaybackRate] = 1.0 if self.is_playing else 0.0
        
        info_center.setNowPlayingInfo_(current_info)
    
    # ========== CUSTOM ACTION HANDLERS ==========
    # Modify these methods to perform your desired actions
    
    def _handle_play(self, event):
        """Handle PLAY command - customize your action here."""
        print("▶️  PLAY pressed")
        self.is_playing = True
        self._update_playback_state()
        
        # === YOUR CUSTOM ACTION HERE ===
        self.on_play()
        
        return 0  # MPRemoteCommandHandlerStatusSuccess
    
    def _handle_pause(self, event):
        """Handle PAUSE command - customize your action here."""
        print("⏸️  PAUSE pressed")
        self.is_playing = False
        self._update_playback_state()
        
        # === YOUR CUSTOM ACTION HERE ===
        self.on_pause()
        
        return 0  # MPRemoteCommandHandlerStatusSuccess
    
    def _handle_toggle_play_pause(self, event):
        """Handle TOGGLE PLAY/PAUSE command - customize your action here."""
        self.is_playing = not self.is_playing
        state = "PLAY" if self.is_playing else "PAUSE"
        print(f"⏯️  TOGGLE pressed -> {state}")
        self._update_playback_state()
        
        # === YOUR CUSTOM ACTION HERE ===
        self.on_toggle_play_pause(self.is_playing)
        
        return 0  # MPRemoteCommandHandlerStatusSuccess
    
    def _handle_next_track(self, event):
        """Handle NEXT TRACK command - customize your action here."""
        print("⏭️  NEXT TRACK pressed")
        
        # === YOUR CUSTOM ACTION HERE ===
        self.on_next_track()
        
        return 0  # MPRemoteCommandHandlerStatusSuccess
    
    def _handle_previous_track(self, event):
        """Handle PREVIOUS TRACK command - customize your action here."""
        print("⏮️  PREVIOUS TRACK pressed")
        
        # === YOUR CUSTOM ACTION HERE ===
        self.on_previous_track()
        
        return 0  # MPRemoteCommandHandlerStatusSuccess
    
    def _handle_stop(self, event):
        """Handle STOP command - customize your action here."""
        print("⏹️  STOP pressed")
        self.is_playing = False
        self.current_position = 0.0
        self._update_playback_state()
        
        # === YOUR CUSTOM ACTION HERE ===
        self.on_stop()
        
        return 0  # MPRemoteCommandHandlerStatusSuccess
    
    def _handle_skip_forward(self, event):
        """Handle SKIP FORWARD command."""
        interval = event.interval() if hasattr(event, 'interval') else 15.0
        print(f"⏩ SKIP FORWARD pressed (+{interval}s)")
        self.current_position = min(self.current_position + interval, self.duration)
        self._update_playback_state()
        self.on_skip_forward(interval)
        return 0
    
    def _handle_skip_backward(self, event):
        """Handle SKIP BACKWARD command."""
        interval = event.interval() if hasattr(event, 'interval') else 15.0
        print(f"⏪ SKIP BACKWARD pressed (-{interval}s)")
        self.current_position = max(self.current_position - interval, 0.0)
        self._update_playback_state()
        self.on_skip_backward(interval)
        return 0
    
    def _handle_seek_forward(self, event):
        """Handle SEEK FORWARD (hold) command."""
        print("⏩ SEEK FORWARD (hold)")
        self.on_seek_forward()
        return 0
    
    def _handle_seek_backward(self, event):
        """Handle SEEK BACKWARD (hold) command."""
        print("⏪ SEEK BACKWARD (hold)")
        self.on_seek_backward()
        return 0
    
    def _handle_change_position(self, event):
        """Handle CHANGE POSITION (scrub) command."""
        new_position = event.positionTime() if hasattr(event, 'positionTime') else 0.0
        print(f"📍 POSITION changed to {new_position:.1f}s")
        self.current_position = new_position
        self._update_playback_state()
        self.on_change_position(new_position)
        return 0
    
    def _handle_like(self, event):
        """Handle LIKE command."""
        print("❤️  LIKE pressed")
        self.on_like()
        return 0
    
    def _handle_dislike(self, event):
        """Handle DISLIKE command."""
        print("👎 DISLIKE pressed")
        self.on_dislike()
        return 0
    
    def _handle_bookmark(self, event):
        """Handle BOOKMARK command."""
        print("🔖 BOOKMARK pressed")
        self.on_bookmark()
        return 0
    
    # ========== OVERRIDE THESE METHODS FOR CUSTOM ACTIONS ==========
    
    def on_play(self):
        """Override this method to define what happens on PLAY."""
        print("   → Custom play action triggered!")
        # Example: subprocess.run(["open", "-a", "Safari"])
    
    def on_pause(self):
        """Override this method to define what happens on PAUSE."""
        print("   → Custom pause action triggered!")
    
    def on_toggle_play_pause(self, is_now_playing: bool):
        """Override this method to define what happens on TOGGLE."""
        print(f"   → Custom toggle action triggered! Now playing: {is_now_playing}")
    
    def on_next_track(self):
        """Override this method to define what happens on NEXT TRACK."""
        print("   → Custom next track action triggered!")
        # Example: Send a keyboard shortcut, trigger an API, etc.
    
    def on_previous_track(self):
        """Override this method to define what happens on PREVIOUS TRACK."""
        print("   → Custom previous track action triggered!")
    
    def on_stop(self):
        """Override this method to define what happens on STOP."""
        print("   → Custom stop action triggered!")
    
    def on_skip_forward(self, interval: float):
        """Override this method to define what happens on SKIP FORWARD."""
        print(f"   → Custom skip forward action triggered! (+{interval}s)")
    
    def on_skip_backward(self, interval: float):
        """Override this method to define what happens on SKIP BACKWARD."""
        print(f"   → Custom skip backward action triggered! (-{interval}s)")
    
    def on_seek_forward(self):
        """Override this method to define what happens on SEEK FORWARD (hold)."""
        print("   → Custom seek forward action triggered!")
    
    def on_seek_backward(self):
        """Override this method to define what happens on SEEK BACKWARD (hold)."""
        print("   → Custom seek backward action triggered!")
    
    def on_change_position(self, position: float):
        """Override this method to define what happens on POSITION CHANGE."""
        print(f"   → Custom position change action triggered! (pos={position}s)")
    
    def on_like(self):
        """Override this method to define what happens on LIKE."""
        print("   → Custom like action triggered!")
    
    def on_dislike(self):
        """Override this method to define what happens on DISLIKE."""
        print("   → Custom dislike action triggered!")
    
    def on_bookmark(self):
        """Override this method to define what happens on BOOKMARK."""
        print("   → Custom bookmark action triggered!")


def main():
    """Main entry point."""
    print("=" * 50)
    print("🎵 macOS Media Controller")
    print("=" * 50)
    print()
    print("This script registers as a fake media player.")
    print("Use media keys or Control Center to trigger actions.")
    print()
    print("Supported actions:")
    print("  • Play / Pause / Toggle / Stop")
    print("  • Next Track / Previous Track")
    print("  • Skip Forward / Skip Backward (+/-15s)")
    print("  • Seek Forward / Seek Backward (hold)")
    print("  • Change Position (scrub)")
    print("  • Like / Dislike / Bookmark")
    print()
    print("Press Ctrl+C to exit.")
    print("=" * 50)
    print()
    
    # Initialize NSApplication (required for receiving events)
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(1)  # NSApplicationActivationPolicyAccessory
    
    # Create media controller
    controller = MediaController()
    
    print("✅ Media Controller is running...")
    print()
    
    # Run the event loop
    try:
        run_loop = NSRunLoop.currentRunLoop()
        while True:
            run_loop.runMode_beforeDate_(
                "kCFRunLoopDefaultMode",
                NSDate.dateWithTimeIntervalSinceNow_(0.5)
            )
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")


if __name__ == "__main__":
    main()
