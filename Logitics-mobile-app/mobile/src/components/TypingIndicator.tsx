import React, { useEffect, useRef } from "react";
import { Animated, View } from "react-native";
import { Icon } from "./Icon";

export function TypingIndicator() {
  const dots = useRef([
    new Animated.Value(0.35),
    new Animated.Value(0.35),
    new Animated.Value(0.35),
  ]).current;

  useEffect(() => {
    const animations = dots.map((dot, index) =>
      Animated.loop(
        Animated.sequence([
          Animated.delay(index * 150),
          Animated.timing(dot, {
            toValue: 1,
            duration: 350,
            useNativeDriver: true,
          }),
          Animated.timing(dot, {
            toValue: 0.35,
            duration: 350,
            useNativeDriver: true,
          }),
        ])
      )
    );

    animations.forEach((anim) => anim.start());
    return () => {
      animations.forEach((anim) => anim.stop());
    };
  }, [dots]);

  return (
    <View
      accessibilityLabel="Assistant is typing"
      className="mt-5 flex-row items-start gap-2.5"
    >
      <View className="h-8 w-8 items-center justify-center rounded-xl bg-[#e8f7f5]">
        <Icon name="spark" size={17} color="#0c8f86" />
      </View>

      <View className="h-10 flex-row items-center gap-1.5 rounded-2xl rounded-tl-md bg-[#f1f5f5] px-4">
        {dots.map((opacity, index) => (
          <Animated.View
            key={index}
            style={{ opacity }}
            className="h-1.5 w-1.5 rounded-full bg-[#72918d]"
          />
        ))}
      </View>
    </View>
  );
}
