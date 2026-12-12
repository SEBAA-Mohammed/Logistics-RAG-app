import React from "react";
import { Pressable, Text, View } from "react-native";

interface ErrorBannerProps {
  message: string;
  onRetry: () => void;
}

export function ErrorBanner({ message, onRetry }: ErrorBannerProps) {
  return (
    <View
      testID="error-banner"
      accessibilityRole="alert"
      accessibilityLabel={message}
      className="mt-5 flex-row items-center justify-between gap-3 rounded-2xl border border-[#f3d5d3] bg-[#fff3f2] px-4 py-3"
    >
      <Text className="flex-1 text-[13px] leading-5 text-[#a43d39]">
        {message}
      </Text>

      <Pressable
        testID="retry-button"
        onPress={onRetry}
        accessibilityRole="button"
        accessibilityLabel="Retry last question"
        className="px-1 py-1 active:opacity-70"
      >
        <Text className="text-[13px] font-bold text-[#a43d39] underline">
          Retry
        </Text>
      </Pressable>
    </View>
  );
}
