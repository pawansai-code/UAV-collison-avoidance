import { useCameraFeed } from "../hooks/useCameraFeed";

export default function CameraFeed() {

  const {
    imageRef,
    connected,
    receiving,
  } = useCameraFeed();

  if (!connected) {
    return (
      <div className="camera-feed">
        <div className="camera-feed__status">
          ROS disconnected
        </div>
      </div>
    );
  }

  if (!receiving) {
    return (
      <div className="camera-feed">
        <div className="camera-feed__status">
          Waiting for camera...
        </div>
      </div>
    );
  }

  return (
    <div className="camera-feed">
      <img
        ref={imageRef}
        alt="Camera feed"
        className="camera-feed__image"
        style={{width: '50%'}}
      />
    </div>
  );
}