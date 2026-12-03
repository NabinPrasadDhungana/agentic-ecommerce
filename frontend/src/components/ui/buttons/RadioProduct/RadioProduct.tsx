import React from "react";

import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";
export default function RadioProduct({ value, setState, selected }: any) {
  const [assigned, setAssigned] = React.useState(selected ?? value[0]);
  // Keep the toggle in sync when the caller supplies the current value
  React.useEffect(() => {
    if (selected !== undefined) setAssigned(selected);
  }, [selected]);
  //@ts-ignore
  const handleChange = (event, newAssigned) => {
    if (newAssigned === null) return;
    setAssigned(newAssigned);
    setState(newAssigned);
  };
  if (!value) return <></>;
  return (
    <ToggleButtonGroup
      exclusive
      value={assigned}
      onChange={handleChange}
      aria-label="text alignment"
    >
      {value.map((val: any) => (
        <ToggleButton value={val} aria-label={val}>
          {val}
        </ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}
