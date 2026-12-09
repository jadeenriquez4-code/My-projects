import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import type { ComponentProps } from "react";
import { twMerge } from "tailwind-merge";

const buttonVariants = cva("button", {
  variants: { variant: { primary: "primary", outline: "outline", ghost: "ghost" } },
  defaultVariants: { variant: "primary" },
});

export function Button({asChild, variant, className, ...props}:
  ComponentProps<"button"> & VariantProps<typeof buttonVariants> & {asChild?: boolean}) {
  const Component = asChild ? Slot : "button";
  return <Component className={twMerge(buttonVariants({variant}), className)} {...props} />;
}
