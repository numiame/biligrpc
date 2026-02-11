import { useEffect, useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { getQRCode, pollQRCode } from '../api/client';
import { useAuthStore } from '../store/authStore';

export function Login() {
  const [qrData, setQrData] = useState<{ url: string; auth_code: string } | null>(null);
  const [status, setStatus] = useState<string>('Loading QR...');
  const { login } = useAuthStore();

  const generateQR = () => {
    setQrData(null);
    setStatus('Loading QR...');
    getQRCode().then((res) => {
      if (res.url && res.auth_code) {
        setQrData(res);
        setStatus('Scan with Bilibili App');
      } else {
        setStatus('Error loading QR');
      }
    }).catch((e) => {
      console.error(e);
      setStatus('Network Error - Check Backend');
    });
  };

  useEffect(() => {
    generateQR();
  }, []);

  useEffect(() => {
    if (!qrData) return;
    const timer = setInterval(async () => {
      try {
        const res = await pollQRCode(qrData.auth_code);

        if (res.status === 'success') {
          clearInterval(timer);
          setStatus('Login Success!');
          login(res.session_id, res.user_id);
        } else if (res.status === 'waiting') {
          setStatus('Waiting for scan...');
        } else if (res.status === 'scanned') {
          setStatus('Please confirm on phone...');
        } else if (res.status === 'expired') {
          setStatus('QR Code Expired');
          clearInterval(timer);
        } else {
          setStatus(res.message || 'Unknown status');
        }
      } catch (e) {
        console.error(e);
      }
    }, 2000);
    return () => clearInterval(timer);
  }, [qrData, login]);

  return (
    <div className="flex flex-col items-center justify-center min-h-screen bg-black text-white p-4">
      <div className="bg-zinc-900 p-8 rounded-2xl shadow-xl flex flex-col items-center gap-6 max-w-sm w-full border border-zinc-800">
        <h1 className="text-2xl font-bold bg-gradient-to-r from-pink-500 to-blue-500 bg-clip-text text-transparent">
          Bilibili Login
        </h1>

        {qrData ? (
          <div className="bg-white p-4 rounded-xl">
            <QRCodeSVG value={qrData.url} size={200} />
          </div>
        ) : (
          <div className="w-48 h-48 bg-zinc-800 animate-pulse rounded-xl flex items-center justify-center text-zinc-500">
            Loading...
          </div>
        )}

        <p className="text-zinc-400 text-center font-medium animate-pulse">{status}</p>

        {status === 'QR Code Expired' && (
          <button
            onClick={generateQR}
            className="px-6 py-2 bg-blue-500 hover:bg-blue-600 rounded-full text-sm font-medium transition-colors"
          >
            Refresh QR Code
          </button>
        )}

        <div className="text-xs text-zinc-600 text-center mt-4 space-y-1">
          <p>Open Bilibili App &rarr; Scan QR Code</p>
          <p>Secure login via TV QR API (access_key)</p>
        </div>
      </div>
    </div>
  );
}