import { api } from '../services/apiClient';

function urlBase64ToUint8Array(base64String) {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  const rawData = window.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; i += 1) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

export function isWebPushSupported() {
  return (
    typeof window !== 'undefined' &&
    'serviceWorker' in navigator &&
    'PushManager' in window &&
    'Notification' in window
  );
}

export async function subscribeDeviceForPush(accessToken) {
  if (!isWebPushSupported()) {
    throw new Error(
      'Push notifications are not supported in this browser. On iPhone, add LAKSHYA to your Home Screen first (iOS 16.4+).',
    );
  }

  const config = await api.getPushConfig();
  if (!config?.configured || !config?.vapid_public_key) {
    throw new Error(
      'Push notifications are not configured on the backend yet (missing VAPID keys).',
    );
  }

  const permission = await Notification.requestPermission();
  if (permission !== 'granted') {
    throw new Error('Notification permission was denied. Enable it in your browser/phone settings.');
  }

  const registration = await navigator.serviceWorker.register('/sw.js');
  await navigator.serviceWorker.ready;

  let subscription = await registration.pushManager.getSubscription();
  if (!subscription) {
    subscription = await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(config.vapid_public_key),
    });
  }

  await api.registerDeviceToken(accessToken, {
    token: JSON.stringify(subscription),
    platform: 'web',
    device_name: navigator.userAgent.slice(0, 100),
  });

  return subscription;
}
