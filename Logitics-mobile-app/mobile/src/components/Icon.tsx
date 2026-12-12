import React from "react";
import Svg, { Circle, Path } from "react-native-svg";

export type IconName =
  | "truck"
  | "document"
  | "container"
  | "hazard"
  | "arrow"
  | "send"
  | "close"
  | "spark"
  | "plus";

interface IconProps {
  name: IconName;
  size?: number;
  color?: string;
}

export function Icon({ name, size = 20, color = "currentColor" }: IconProps) {
  const strokeProps = {
    stroke: color,
    strokeWidth: 1.6,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    fill: "none",
  };

  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" accessibilityElementsHidden>
      {name === "truck" && (
        <>
          <Path d="M3 5h12v11H3zM15 9h3l3 3v4h-6z" {...strokeProps} />
          <Circle cx={7} cy={17} r={2} {...strokeProps} />
          <Circle cx={18} cy={17} r={2} {...strokeProps} />
        </>
      )}
      {name === "document" && (
        <Path d="M6 3h8l4 4v14H6zM14 3v5h5M9 12h6M9 16h6" {...strokeProps} />
      )}
      {name === "container" && (
        <Path
          d="M3 7h18v11H3zM7 7v11M11 7v11M15 7v11M19 7v11M5 21h14"
          {...strokeProps}
        />
      )}
      {name === "hazard" && (
        <Path d="M12 3 3 20h18L12 3zM12 9v4M12 17h.01" {...strokeProps} />
      )}
      {name === "arrow" && (
        <Path d="M5 12h14M14 7l5 5-5 5" {...strokeProps} />
      )}
      {name === "send" && (
        <Path d="M12 19V5M6 11l6-6 6 6" {...strokeProps} />
      )}
      {name === "close" && (
        <Path d="M6 6l12 12M18 6 6 18" {...strokeProps} />
      )}
      {name === "spark" && (
        <Path
          d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3zM19 16l.7 2.3L22 19l-2.3.7L19 22l-.7-2.3L16 19l2.3-.7L19 16z"
          {...strokeProps}
        />
      )}
      {name === "plus" && <Path d="M12 5v14M5 12h14" {...strokeProps} />}
    </Svg>
  );
}
