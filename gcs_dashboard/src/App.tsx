import MissionUploader from "./components/MissionUploader";
import ros from "./ros/ros";

function App() { return <MissionUploader ros={ros} />; }

export default App;
