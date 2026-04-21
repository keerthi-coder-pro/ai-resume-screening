import React from "react";

function App() {

  const uploadFile = async (e) => {
    const file = e.target.files[0];

    const formData = new FormData();
    formData.append("file", file);
    formData.append("job_description", "Looking for Python ML");

    const res = await fetch("http://localhost:8000/analyze", {
      method: "POST",
      body: formData
    });

    const data = await res.json();
    console.log(data);
    alert("Check console for result");
  };

  return (
    <div style={{ padding: "40px" }}>
      <h1>AI Resume Screening</h1>
      <input type="file" onChange={uploadFile} />
    </div>
  );
}

export default App;