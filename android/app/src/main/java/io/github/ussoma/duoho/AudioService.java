package io.github.ussoma.duoho;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.ServiceInfo;
import android.graphics.BitmapFactory;
import android.graphics.drawable.Icon;
import android.media.AudioAttributes;
import android.media.AudioManager;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;

/** Садои дарс бо экрани хомӯш қатъ намешавад; дар огоҳинома ва экрани қулф тугмаҳои «Хондан/Ист» ҳастанд. */
public class AudioService extends Service {
    interface Sink { void js(String code); }
    static Sink sink;
    static boolean playing;
    private static AudioService me;
    private static String title = "", sub = "";
    private static long pos, dur;
    private static final String CH = "audio", ACT = "io.github.ussoma.duoho.CMD";

    private MediaSession session;
    private PowerManager.WakeLock lock;
    private boolean noisy, fg;
    private final Handler idle = new Handler(Looper.getMainLooper());
    private final Runnable sleep = this::stopSelf;
    private final BroadcastReceiver unplug = new BroadcastReceiver() {
        @Override public void onReceive(Context c, Intent i) { send("duohoMedia('pause')"); }
    };

    static void update(Context c, String state, String t, String s, long p, long d) {
        title = t; sub = s; pos = p; dur = d;
        if (state.equals("stop")) { stop(c); return; }
        playing = state.equals("play");
        if (me != null && me.fg) { me.apply(); return; }
        if (!playing) return;
        /* пахш дар худи барнома мешавад, пас startService кифоя аст */
        try { c.startService(new Intent(c, AudioService.class)); } catch (IllegalStateException e) { /* аз замина: садо бе огоҳинома идома меёбад */ }
    }

    static void stop(Context c) {
        playing = false;
        if (me != null) c.stopService(new Intent(c, AudioService.class));
    }

    static void send(String js) { if (sink != null) sink.js(js); }

    @Override
    public void onCreate() {
        super.onCreate();
        me = this;
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel ch = new NotificationChannel(CH, getString(R.string.channel), NotificationManager.IMPORTANCE_LOW);
            ch.setShowBadge(false);
            getSystemService(NotificationManager.class).createNotificationChannel(ch);
        }
        session = new MediaSession(this, "duoho");
        session.setCallback(new MediaSession.Callback() {
            @Override public void onPlay() { send("duohoMedia('play')"); }
            @Override public void onPause() { send("duohoMedia('pause')"); }
            @Override public void onStop() { send("duohoMedia('pause')"); }
            @Override public void onSeekTo(long p) { send("duohoMedia('seek'," + p + ")"); }
            @Override public void onRewind() { send("duohoMedia('skip',-15000)"); }
            @Override public void onFastForward() { send("duohoMedia('skip',15000)"); }
        });
        session.setPlaybackToLocal(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
        session.setActive(true);
        lock = ((PowerManager) getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "duoho:audio");
        lock.setReferenceCounted(false);
    }

    @Override
    public int onStartCommand(Intent i, int flags, int id) {
        if (i != null && ACT.equals(i.getAction())) {
            String c = i.getStringExtra("c");
            if (c != null) send(c);
            if (!fg) stopSelf();
            return START_NOT_STICKY;
        }
        apply();
        return START_NOT_STICKY;
    }

    /** Ҳолати «хондан/ист»-ро ба огоҳинома, қулфи хоб ва гӯшмонак мерасонад. */
    private void apply() {
        try {
            show(true);
            fg = true;
        } catch (IllegalStateException e) {
            stopSelf();
            return;
        }
        idle.removeCallbacks(sleep);
        if (playing) {
            lock.acquire(4 * 60 * 60 * 1000L);
            if (!noisy) {
                IntentFilter f = new IntentFilter(AudioManager.ACTION_AUDIO_BECOMING_NOISY);
                if (Build.VERSION.SDK_INT >= 33) registerReceiver(unplug, f, Context.RECEIVER_NOT_EXPORTED); else registerReceiver(unplug, f);
                noisy = true;
            }
        } else {
            if (lock.isHeld()) lock.release();
            idle.postDelayed(sleep, 20 * 60 * 1000L); /* 20 дақиқа ист — огоҳинома меравад */
        }
    }

    private Notification.Action act(int icon, int label, String js, int code) {
        PendingIntent p = PendingIntent.getService(this, code, new Intent(this, AudioService.class).setAction(ACT).putExtra("c", js), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Action.Builder(Icon.createWithResource(this, icon), getString(label), p).build();
    }

    @SuppressWarnings("deprecation")
    private void show(boolean front) {
        session.setMetadata(new MediaMetadata.Builder()
                .putString(MediaMetadata.METADATA_KEY_TITLE, title)
                .putString(MediaMetadata.METADATA_KEY_ARTIST, sub)
                .putLong(MediaMetadata.METADATA_KEY_DURATION, dur > 0 ? dur : -1)
                .putBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART, BitmapFactory.decodeResource(getResources(), R.mipmap.ic_launcher)).build());
        session.setPlaybackState(new PlaybackState.Builder()
                .setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE | PlaybackState.ACTION_PLAY_PAUSE | PlaybackState.ACTION_SEEK_TO | PlaybackState.ACTION_REWIND | PlaybackState.ACTION_FAST_FORWARD)
                .setState(playing ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED, pos, playing ? 1f : 0f).build());
        PendingIntent open = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP), PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
        b.setSmallIcon(R.drawable.ic_note).setContentTitle(title).setContentText(sub).setContentIntent(open)
                .setColor(getColor(R.color.lapis)).setShowWhen(false).setOngoing(playing).setVisibility(Notification.VISIBILITY_PUBLIC)
                .addAction(act(R.drawable.ic_back, R.string.back15, "duohoMedia('skip',-15000)", 1))
                .addAction(playing ? act(R.drawable.ic_pause, R.string.pause, "duohoMedia('pause')", 2) : act(R.drawable.ic_play, R.string.play, "duohoMedia('play')", 3))
                .addAction(act(R.drawable.ic_fwd, R.string.fwd15, "duohoMedia('skip',15000)", 4))
                .setStyle(new Notification.MediaStyle().setMediaSession(session.getSessionToken()).setShowActionsInCompactView(0, 1, 2));
        Notification n = b.build();
        if (front) {
            if (Build.VERSION.SDK_INT >= 29) startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK); else startForeground(1, n);
        } else getSystemService(NotificationManager.class).notify(1, n);
    }

    @Override
    public void onTaskRemoved(Intent i) { stopSelf(); }

    @Override
    public void onDestroy() {
        idle.removeCallbacks(sleep);
        if (noisy) unregisterReceiver(unplug);
        if (lock.isHeld()) lock.release();
        session.release();
        stopForeground(true);
        getSystemService(NotificationManager.class).cancel(1);
        me = null; playing = false;
        super.onDestroy();
    }

    @Override public IBinder onBind(Intent i) { return null; }
}
