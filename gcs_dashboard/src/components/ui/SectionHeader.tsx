import React from "react";

export type ActionButtonVariant = "danger" | "success" | "primary" | "secondary";

export interface HeaderActionButton {
  label: string;
  onClick?: () => void;
  variant?: ActionButtonVariant;
  disabled?: boolean;
  className?: string;
}

export interface SectionHeaderProps {
  title: string;
  actionButton?: HeaderActionButton;
  children?: React.ReactNode;
  className?: string;
  barColor?: string;
}

const variantStyles: Record<ActionButtonVariant, string> = {
  danger: "bg-red-600 hover:bg-red-700 active:bg-red-800 text-white",
  success: "bg-emerald-600 hover:bg-emerald-700 active:bg-emerald-800 text-white",
  primary: "bg-blue-600 hover:bg-blue-700 active:bg-blue-800 text-white",
  secondary: "bg-slate-200 hover:bg-slate-300 active:bg-slate-400 text-slate-800",
};

export default function SectionHeader({
  title,
  actionButton,
  children,
  className = "",
  barColor = "bg-blue-600",
}: SectionHeaderProps) {
  return (
    <div className={`flex items-center justify-between mb-4 ${className}`}>
      <div className="flex items-center gap-2.5">
        <span className={`w-1 h-5 ${barColor} rounded-none inline-block shrink-0`} />
        <h2 className="text-base font-bold uppercase tracking-wider text-slate-900">
          {title}
        </h2>
      </div>

      <div className="flex items-center gap-2">
        {actionButton && (
          <button
            type="button"
            onClick={actionButton.onClick}
            disabled={actionButton.disabled}
            className={`cursor-pointer px-5 py-2 rounded-none text-xs font-bold uppercase tracking-wider transition-colors disabled:opacity-50 disabled:cursor-not-allowed shadow-xs ${
              variantStyles[actionButton.variant ?? "primary"]
            } ${actionButton.className ?? ""}`}
          >
            {actionButton.label}
          </button>
        )}
        {children}
      </div>
    </div>
  );
}
