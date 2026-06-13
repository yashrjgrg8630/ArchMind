import React, { useState } from 'react';
import { getVsCodeApi } from '../utilities/vscode';
import { Mail, Lock, Code2, Globe, ShieldCheck } from 'lucide-react';

export const LoginScreen: React.FC<{ onLogin: () => void }> = ({ onLogin }) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isSignup, setIsSignup] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const vscode = getVsCodeApi();

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const endpoint = isSignup ? '/auth/signup' : '/auth/login';
      
      const payload = isSignup 
        ? JSON.stringify({ email, password })
        : new URLSearchParams({ username: email, password });

      const headers = isSignup 
        ? { 'Content-Type': 'application/json' }
        : { 'Content-Type': 'application/x-www-form-urlencoded' };

      const response = await fetch(`http://localhost:8006${endpoint}`, {
        method: 'POST',
        headers,
        body: payload
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Authentication failed');
      }

      const data = await response.json();
      localStorage.setItem('archmind_token', data.access_token);
      onLogin();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const handleGithubLogin = () => {
    vscode.postMessage({ type: 'loginWithGithub' });
  };

  const handleGoogleLogin = () => {
    vscode.postMessage({ type: 'loginWithGoogle' });
  };

  return (
    <div style={{
      display: 'flex', 
      justifyContent: 'center', 
      alignItems: 'center', 
      height: '100vh', 
      flexDirection: 'column',
      background: 'radial-gradient(circle at top right, rgba(0,102,255,0.1), transparent 40%), radial-gradient(circle at bottom left, rgba(255,0,128,0.05), transparent 40%)'
    }}>
      <div style={{
        width: '420px', 
        padding: '40px', 
        border: '1px solid rgba(255, 255, 255, 0.1)', 
        borderRadius: '16px', 
        background: 'rgba(30, 30, 30, 0.6)',
        backdropFilter: 'blur(10px)',
        boxShadow: '0 20px 40px rgba(0,0,0,0.4)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center'
      }}>
        <div style={{
          width: '64px',
          height: '64px',
          borderRadius: '16px',
          background: 'linear-gradient(135deg, #0066FF 0%, #00C6FF 100%)',
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          marginBottom: '24px',
          boxShadow: '0 8px 16px rgba(0,102,255,0.3)'
        }}>
          <ShieldCheck size={36} color="white" />
        </div>

        <h2 style={{ 
          textAlign: 'center', 
          marginBottom: '8px', 
          fontSize: '24px', 
          fontWeight: 600,
          background: 'linear-gradient(to right, #fff, #aaa)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent'
        }}>
          Welcome to ArchMind
        </h2>
        <p style={{ color: '#888', marginBottom: '32px', textAlign: 'center', fontSize: '14px' }}>
          Secure access to your enterprise architecture.
        </p>
        
        {error && (
          <div style={{ 
            width: '100%',
            color: '#FF6B6B', 
            marginBottom: '20px', 
            padding: '12px', 
            background: 'rgba(255, 107, 107, 0.1)',
            border: '1px solid rgba(255, 107, 107, 0.2)', 
            borderRadius: '8px',
            fontSize: '13px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px'
          }}>
            <ShieldCheck size={16} /> {error}
          </div>
        )}

        <form onSubmit={handleAuth} style={{ width: '100%', display: 'flex', flexDirection: 'column', gap: '20px' }}>
          <div style={{ position: 'relative' }}>
            <Mail size={18} color="#888" style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)' }} />
            <input 
              type="email" 
              placeholder="Email address"
              value={email} 
              onChange={e => setEmail(e.target.value)}
              style={{ 
                width: '100%',
                padding: '12px 12px 12px 42px', 
                background: 'rgba(0,0,0,0.2)', 
                color: '#fff', 
                border: '1px solid rgba(255,255,255,0.1)', 
                borderRadius: '8px',
                fontSize: '14px',
                outline: 'none',
                transition: 'border-color 0.2s'
              }}
              onFocus={e => e.target.style.borderColor = '#0066FF'}
              onBlur={e => e.target.style.borderColor = 'rgba(255,255,255,0.1)'}
              required 
            />
          </div>
          
          <div style={{ position: 'relative' }}>
            <Lock size={18} color="#888" style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)' }} />
            <input 
              type="password" 
              placeholder="Password"
              value={password} 
              onChange={e => setPassword(e.target.value)}
              style={{ 
                width: '100%',
                padding: '12px 12px 12px 42px', 
                background: 'rgba(0,0,0,0.2)', 
                color: '#fff', 
                border: '1px solid rgba(255,255,255,0.1)', 
                borderRadius: '8px',
                fontSize: '14px',
                outline: 'none',
                transition: 'border-color 0.2s'
              }}
              onFocus={e => e.target.style.borderColor = '#0066FF'}
              onBlur={e => e.target.style.borderColor = 'rgba(255,255,255,0.1)'}
              required 
            />
          </div>
          
          <button type="submit" style={{ 
            padding: '12px', 
            background: 'linear-gradient(135deg, #0066FF 0%, #0099FF 100%)', 
            color: 'white', 
            border: 'none', 
            borderRadius: '8px', 
            cursor: 'pointer', 
            marginTop: '8px',
            fontSize: '14px',
            fontWeight: 600,
            boxShadow: '0 4px 12px rgba(0,102,255,0.3)',
            transition: 'transform 0.1s, boxShadow 0.1s'
          }}
          onMouseDown={e => e.currentTarget.style.transform = 'scale(0.98)'}
          onMouseUp={e => e.currentTarget.style.transform = 'scale(1)'}
          >
            {isSignup ? 'Create Account' : 'Sign In'}
          </button>
        </form>

        <div style={{ textAlign: 'center', margin: '20px 0', color: '#888', fontSize: '13px' }}>
          <span style={{ cursor: 'pointer', textDecoration: 'none', color: '#0066FF', fontWeight: 500 }} onClick={() => setIsSignup(!isSignup)}>
            {isSignup ? 'Already have an account? Sign In' : 'Need an account? Sign Up'}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', width: '100%', margin: '16px 0' }}>
          <div style={{ flex: 1, height: '1px', background: 'rgba(255,255,255,0.1)' }} />
          <span style={{ padding: '0 16px', color: '#666', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '1px' }}>Or connect with</span>
          <div style={{ flex: 1, height: '1px', background: 'rgba(255,255,255,0.1)' }} />
        </div>

        <div style={{ display: 'flex', width: '100%', gap: '12px' }}>
          <button onClick={handleGithubLogin} style={{ 
            flex: 1,
            padding: '10px', 
            background: 'rgba(255,255,255,0.05)', 
            color: 'white', 
            border: '1px solid rgba(255,255,255,0.1)', 
            borderRadius: '8px', 
            cursor: 'pointer', 
            display: 'flex', 
            alignItems: 'center', 
            justifyContent: 'center', 
            gap: '8px',
            fontSize: '13px',
            transition: 'background 0.2s'
          }}
          onMouseOver={e => e.currentTarget.style.background = 'rgba(255,255,255,0.1)'}
          onMouseOut={e => e.currentTarget.style.background = 'rgba(255,255,255,0.05)'}
          >
            <Code2 size={18} />
            GitHub
          </button>
          
          <button onClick={handleGoogleLogin} style={{ 
            flex: 1,
            padding: '10px', 
            background: 'rgba(255,255,255,0.05)', 
            color: 'white', 
            border: '1px solid rgba(255,255,255,0.1)', 
            borderRadius: '8px', 
            cursor: 'pointer', 
            display: 'flex', 
            alignItems: 'center', 
            justifyContent: 'center', 
            gap: '8px',
            fontSize: '13px',
            transition: 'background 0.2s'
          }}
          onMouseOver={e => e.currentTarget.style.background = 'rgba(255,255,255,0.1)'}
          onMouseOut={e => e.currentTarget.style.background = 'rgba(255,255,255,0.05)'}
          >
            <Globe size={18} />
            Google
          </button>
        </div>
      </div>
    </div>
  );
};
