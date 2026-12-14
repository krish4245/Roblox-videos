import React from 'react';
import {AbsoluteFill} from 'remotion';

/** Shown instead of a missing asset. Never replaced by code-drawn art. */
export const Placeholder: React.FC<{file?: string | null; note?: string}> = ({
  file,
  note,
}) => (
  <AbsoluteFill
    style={{
      backgroundColor: '#1b1b26',
      border: '8px dashed #ff4d6d',
      justifyContent: 'center',
      alignItems: 'center',
      padding: 80,
      textAlign: 'center',
      fontFamily: 'system-ui, sans-serif',
      color: '#ff4d6d',
    }}
  >
    <div style={{fontSize: 64, fontWeight: 800}}>MISSING ASSET</div>
    <div style={{fontSize: 40, marginTop: 24, color: '#ffffff'}}>
      {file ?? '(no file set)'}
    </div>
    {note ? (
      <div style={{fontSize: 34, marginTop: 24, color: '#b9b9c9'}}>{note}</div>
    ) : null}
  </AbsoluteFill>
);
