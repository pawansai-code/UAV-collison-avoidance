import { useEffect, useRef, useState } from "react";

import ros from "../ros/ros";
import { subscribeCamera } from "../ros/topics/camera";

interface CameraState {
  imageRef: React.RefObject<HTMLImageElement | null>;
  connected: boolean;
  receiving: boolean;
}

export function useCameraFeed(
  namespace: string
): CameraState {

  const imageRef = useRef<HTMLImageElement>(null);

  const [connected, setConnected] = useState(false);
  const [receiving, setReceiving] = useState(false);

  useEffect(() => {

    const handleConnection = () => {
      setConnected(true);
    };

    const handleClose = () => {
      setConnected(false);
      setReceiving(false);
    };

    ros.on("connection", handleConnection);
    ros.on("close", handleClose);

    setConnected(ros.isConnected);

    setReceiving(false);

    const unsubscribe = subscribeCamera(
      namespace,
      (frame) => {

        setReceiving(true);

        if (imageRef.current) {
          imageRef.current.src =
            `data:image/jpeg;base64,${frame.data}`;
        }
      }
    );

    return () => {
      ros.off("connection", handleConnection);
      ros.off("close", handleClose);
      unsubscribe();
    };

  }, [namespace]);

  return {
    imageRef,
    connected,
    receiving,
  };
}