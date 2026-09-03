import { useState, type ChangeEvent } from "react";
import * as ROSLIB from "roslib";

interface MissionUploaderProps {
  ros: ROSLIB.Ros;
}

export default function MissionUploader({
  ros,
}: MissionUploaderProps) {
  const [fileName, setFileName] = useState<string>("");

  const uploadMission = async (
    event: ChangeEvent<HTMLInputElement>
  ): Promise<void> => {
    const file = event.target.files?.[0];

    if (!file) {
      return;
    }

    if (!file.name.toLowerCase().endsWith(".kml")) {
      alert("Please select a KML file.");
      return;
    }

    setFileName(file.name);

    try {
      // Read KML file as text
      const kmlText = await file.text();

      console.log("KML uploaded:");
      console.log(kmlText);

      // ROS topic
      const missionTopic = new ROSLIB.Topic({
        ros,
        name: "/nidar/mission/kml",
        messageType: "std_msgs/String",
      });

      // Publish KML XML to ROS
      missionTopic.publish({
          data: kmlText,
      });

      console.log("KML sent to ROS");
    } catch (error) {
      console.error("Failed to read KML file:", error);
    }
  };

  return (
    <div>
      <h3>Upload Mission</h3>

      <input
        type="file"
        accept=".kml,application/vnd.google-earth.kml+xml"
        onChange={uploadMission}
      />

      {fileName && (
        <p>
          Selected: <strong>{fileName}</strong>
        </p>
      )}
    </div>
  );
}