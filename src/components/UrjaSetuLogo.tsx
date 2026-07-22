import React from 'react';

interface UrjaSetuLogoProps {
  className?: string;
  size?: 'sm' | 'md' | 'lg' | 'xl';
  showText?: boolean;
}

export const UrjaSetuLogo: React.FC<UrjaSetuLogoProps> = ({ 
  className = '', 
  size = 'md',
  showText = true 
}) => {
  const sizeDimensions = {
    sm: 'w-6 h-6',
    md: 'w-10 h-10',
    lg: 'w-20 h-20',
    xl: 'w-32 h-32'
  };

  const textSizeClasses = {
    sm: 'text-xs',
    md: 'text-sm',
    lg: 'text-lg tracking-widest',
    xl: 'text-2xl tracking-[0.25em]'
  };

  return (
    <div className={`flex flex-col items-center justify-center select-none ${className}`}>
      {/* Tactical Shield Emblem SVG */}
      <div className={`relative flex items-center justify-center ${sizeDimensions[size]}`}>
        <svg 
          viewBox="0 0 200 240" 
          fill="none" 
          xmlns="http://www.w3.org/2000/svg"
          className="w-full h-full drop-shadow-[0_0_15px_rgba(56,189,248,0.3)]"
        >
          <defs>
            <linearGradient id="shieldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#1e293b" />
              <stop offset="50%" stopColor="#0f172a" />
              <stop offset="100%" stopColor="#051424" />
            </linearGradient>
            
            <linearGradient id="metalBorder" x1="0%" y1="0%" x2="0%" y2="100%">
              <stop offset="0%" stopColor="#64748b" />
              <stop offset="50%" stopColor="#334155" />
              <stop offset="100%" stopColor="#1e293b" />
            </linearGradient>

            <linearGradient id="cyanGlow" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#38bdf8" />
              <stop offset="100%" stopColor="#0284c7" />
            </linearGradient>

            <filter id="glowEffect" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feComposite in="SourceGraphic" in2="blur" operator="over" />
            </filter>
          </defs>

          {/* Outer Metallic Shield Boundary */}
          <path 
            d="M 100 10 L 185 45 C 185 140 150 195 100 230 C 50 195 15 140 15 45 Z" 
            fill="url(#shieldGrad)" 
            stroke="url(#metalBorder)" 
            strokeWidth="10"
            strokeLinejoin="round"
          />

          {/* Inner Inset Bevel */}
          <path 
            d="M 100 22 L 172 52 C 172 132 142 182 100 215 C 58 182 28 132 28 52 Z" 
            fill="none" 
            stroke="#334155" 
            strokeWidth="3"
          />

          {/* Top Geometric Chevron Structure */}
          <path 
            d="M 100 35 L 145 65 L 130 80 L 100 60 L 70 80 L 55 65 Z" 
            fill="#1e293b" 
            stroke="#475569" 
            strokeWidth="2"
          />

          {/* Lightning Graphic Left */}
          <path 
            d="M 50 75 L 75 75 L 60 110 L 80 110 L 45 150 L 55 120 L 40 120 Z" 
            fill="url(#cyanGlow)"
            filter="url(#glowEffect)"
          />

          {/* Lightning Graphic Right */}
          <path 
            d="M 150 75 L 125 75 L 140 110 L 120 110 L 155 150 L 145 120 L 160 120 Z" 
            fill="url(#cyanGlow)"
            filter="url(#glowEffect)"
          />

          {/* Center Vertical Pillar */}
          <rect x="94" y="55" width="12" height="110" fill="#334155" rx="2" />

          {/* Suspension Bridge Graphic */}
          <g filter="url(#glowEffect)">
            {/* Bridge Cable Curves */}
            <path 
              d="M 30 135 Q 65 150 100 135 Q 135 150 170 135" 
              fill="none" 
              stroke="#38bdf8" 
              strokeWidth="4"
            />
            {/* Main Towers */}
            <line x1="65" y1="110" x2="65" y2="155" stroke="#38bdf8" strokeWidth="4" />
            <line x1="135" y1="110" x2="135" y2="155" stroke="#38bdf8" strokeWidth="4" />
            
            {/* Bridge Deck */}
            <line x1="28" y1="135" x2="172" y2="135" stroke="#0284c7" strokeWidth="5" />

            {/* Vertical Suspender Cables */}
            <line x1="45" y1="135" x2="45" y2="142" stroke="#38bdf8" strokeWidth="1.5" />
            <line x1="85" y1="135" x2="85" y2="142" stroke="#38bdf8" strokeWidth="1.5" />
            <line x1="115" y1="135" x2="115" y2="142" stroke="#38bdf8" strokeWidth="1.5" />
            <line x1="155" y1="135" x2="155" y2="142" stroke="#38bdf8" strokeWidth="1.5" />
          </g>

          {/* Bottom Chevron Chevron Wings */}
          <path 
            d="M 60 170 L 100 195 L 140 170 L 128 182 L 100 202 L 72 182 Z" 
            fill="#38bdf8" 
          />
        </svg>
      </div>

      {showText && (
        <span className={`font-mono font-extrabold text-[#d4e4fa] mt-1.5 uppercase ${textSizeClasses[size]}`}>
          URJA SETU
        </span>
      )}
    </div>
  );
};
