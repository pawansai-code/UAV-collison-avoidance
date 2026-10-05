import { useEffect, useRef, useState } from "react";
import { useRosStore } from "../stores/useRosStore";
import { subscribeCamera } from "../ros/topic/camera";

interface CameraState {
  imageRef: React.RefObject<HTMLImageElement | null>;
  connected: boolean;
  receiving: boolean;
}

export function useCameraFeed(namespace: string): CameraState {
  const imageRef = useRef<HTMLImageElement>(null);
  const connected = useRosStore((s) => s.status === "connected");
  const [receiving, setReceiving] = useState(false);

  useEffect(() => {
    if (!connected) {
      setReceiving(false);
      if (imageRef.current) {
        imageRef.current.src = "";
      }
      return;
    }

    let timeoutId: ReturnType<typeof setTimeout> | null = null;

    const resetTimeout = () => {
      if (timeoutId) clearTimeout(timeoutId);
      timeoutId = setTimeout(() => {
        setReceiving(false);
        if (imageRef.current) {
          imageRef.current.src = "";
        }
      }, 2500);
    };

    const unsubscribe = subscribeCamera(namespace, (frame) => {
      setReceiving(true);
      resetTimeout();
      if (imageRef.current) {
        imageRef.current.src = `data:image/jpeg;base64,${frame.data}`;
      }
    });

    return () => {
      if (timeoutId) clearTimeout(timeoutId);
      unsubscribe();
      setReceiving(false);
      if (imageRef.current) {
        imageRef.current.src = "";
      }
    };
  }, [namespace, connected]);

  return {
    imageRef,
    connected,
    receiving: connected && receiving,
  };
}