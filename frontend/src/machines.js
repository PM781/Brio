// vehicles.vehicle_type values that mean "plant machine / site equipment" rather than a transport truck.
export const MACHINE_TYPES = [
  ["primary_crusher", "Primary crusher"],
  ["cone_crusher", "Cone crusher"],
  ["vsi", "VSI"],
  ["screen", "Screen"],
  ["loader", "Loader"],
  ["excavator", "Excavator / Hitachi"],
  ["compressor", "Compressor"],
  ["other_machine", "Other machine"],
];

const MACHINE_KEYS = MACHINE_TYPES.map(([k]) => k);
export const isMachine = (v) => MACHINE_KEYS.includes(v.vehicle_type);
