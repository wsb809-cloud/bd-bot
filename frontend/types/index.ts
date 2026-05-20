export type Coordinates = {
  lat: number;
  lng: number;
};

export type Facility = {
  category: string;
  name: string;
  address: string | null;
  lat: number;
  lng: number;
  distance_m: number;
  place_url: string | null;
};

export type Contributing = {
  reason: string;
  delta: number;
  count: number;
};

export type CategoryCode =
  | "transport"
  | "education"
  | "lifestyle"
  | "nature"
  | "investment"
  | "risk";

export type Category = {
  code: CategoryCode;
  label_ko: string;
  icon: string;
  score: number;
  contributing: Contributing[];
};

export type ScoreResponse = {
  address: string;
  normalized_address: string;
  coordinates: Coordinates;
  final_score: number;
  grade: string;
  categories: Category[];
  nearby_facilities: Facility[];
  nimby_facilities: Facility[];
};

export type ApiError = {
  error: {
    code: string;
    message: string;
    detail?: Record<string, unknown>;
  };
};

// --- Heatmap ---
export type GridCell = {
  lat: number;
  lng: number;
  final_score: number;
  grade: string;
  top_categories: Category[];
};

export type GridResponse = {
  center: Coordinates;
  radius_m: number;
  cells: GridCell[];
};

// --- UI metadata ---
export const CATEGORY_META: Record<CategoryCode, { color: string; bg: string }> = {
  transport:  { color: "#f97316", bg: "bg-orange-500"  },
  education:  { color: "#3b82f6", bg: "bg-blue-500"    },
  lifestyle:  { color: "#a855f7", bg: "bg-purple-500"  },
  nature:     { color: "#10b981", bg: "bg-emerald-500" },
  investment: { color: "#eab308", bg: "bg-yellow-500"  },
  risk:       { color: "#ef4444", bg: "bg-red-500"     },
};

export const POI_LABEL_KO: Record<string, string> = {
  subway: "지하철",
  school: "초등학교",
  hospital: "병원",
  park: "공원",
  cafe: "스타벅스",
  department_store: "백화점",
  bus_stop: "버스정류장",
  express_bus: "광역버스",
  convenience_store: "편의점",
  starfield: "스타필드",
  hangang: "한강공원",
  academy_zone: "학원가",
  pb_center: "은행 PB센터",
  incinerator: "소각장",
  prison: "교도소",
  funeral: "장례식장",
  factory: "산업단지",
};

export const POI_COLOR: Record<string, string> = {
  subway: "#f97316",
  bus_stop: "#fb923c",
  express_bus: "#dc2626",  // 빨간버스
  school: "#3b82f6",
  academy_zone: "#60a5fa",
  hospital: "#a855f7",
  cafe: "#c084fc",
  department_store: "#9333ea",
  convenience_store: "#7c3aed",
  park: "#10b981",
  hangang: "#06b6d4",
  starfield: "#eab308",
  pb_center: "#facc15",
  // NIMBY (red shades)
  incinerator: "#ef4444",
  prison: "#dc2626",
  funeral: "#b91c1c",
  factory: "#991b1b",
};

export function gradeColor(grade: string): string {
  switch (grade) {
    case "S+": return "#7c3aed";  // 보라 (최상위)
    case "S":  return "#10b981";  // 초록
    case "A":  return "#3b82f6";  // 파랑
    case "B":  return "#eab308";  // 노랑
    case "C":  return "#f97316";  // 주황
    case "D":  return "#ef4444";  // 빨강 (NIMBY 누적)
    default:   return "#64748b";
  }
}
