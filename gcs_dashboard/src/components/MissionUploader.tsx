import MissionMap from "./MissionMap";

import {
  useMissionUploader,
} from "../hooks/useMissionUploader";

export default function MissionUploader() {

  const {
    file,
    boundary,

    loading,
    fileError,

    feedback,
    result,
    missionError,

    missionRunning,

    handleFileChange,
    startMission,
    cancel,
  } = useMissionUploader();

  return (
    <div>

      <h2>
        Mission
      </h2>

      <input
        type="file"
        accept=".kml"
        onChange={handleFileChange}
        disabled={missionRunning}
      />

      {loading && (
        <p>
          Loading mission...
        </p>
      )}

      {fileError && (
        <p>
          {fileError}
        </p>
      )}

      {file && (
        <p>
          Selected: {file.name}
        </p>
      )}

      {boundary && (
        <MissionMap
          boundary={boundary}
        />
      )}

      {boundary && !missionRunning && (
        <button
          onClick={startMission}
        >
          Start Mission
        </button>
      )}

      {missionRunning && (
        <button
          onClick={cancel}
        >
          Cancel Mission
        </button>
      )}

      {feedback && (
        <div>

          <p>
            Progress:{" "}
            {feedback.progress}%
          </p>

          <p>
            State:{" "}
            {feedback.state}
          </p>

          <p>
            Task:{" "}
            {feedback.current_task}
          </p>

        </div>
      )}

      {result && (
        <p>
          {result.message}
        </p>
      )}

      {missionError && (
        <p>
          {missionError}
        </p>
      )}

    </div>
  );
}