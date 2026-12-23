import type { AnchorHTMLAttributes, ButtonHTMLAttributes, ReactNode } from "react";
import { Link, type LinkProps } from "react-router";
import { Icon, type IconName } from "./Icon";

// 화면의 모든 버튼은 이 파일의 컴포넌트로만 만든다(M9). <button> 태그는 여기에만 있다
export type ButtonVariant = "primary" | "secondary" | "ghost";
export type ButtonSize = "sm" | "md" | "lg";

interface Look {
  variant?: ButtonVariant;
  size?: ButtonSize;
  icon?: IconName;
  iconEnd?: IconName;
  /** 단축키 표시(예: "Ctrl+Enter") */
  kbd?: string;
  className?: string;
  children?: ReactNode;
}

function classes({ variant = "secondary", size = "md", className }: Look): string {
  return ["btn", variant, size, className].filter(Boolean).join(" ");
}

function iconSize(size: ButtonSize = "md"): number {
  return size === "sm" ? 14 : size === "lg" ? 18 : 16;
}

function Content({ icon, iconEnd, kbd, size, children }: Look) {
  return (
    <>
      {icon && <Icon name={icon} size={iconSize(size)} />}
      {children}
      {kbd && <span className="kbd">{kbd}</span>}
      {iconEnd && <Icon name={iconEnd} size={iconSize(size)} />}
    </>
  );
}

type ButtonProps = Look & Omit<ButtonHTMLAttributes<HTMLButtonElement>, "className" | "children">;

export function Button({ variant, size, icon, iconEnd, kbd, className, children, type, ...rest }: ButtonProps) {
  return (
    <button type={type ?? "button"} className={classes({ variant, size, className })} {...rest}>
      <Content icon={icon} iconEnd={iconEnd} kbd={kbd} size={size}>
        {children}
      </Content>
    </button>
  );
}

type ButtonLinkProps = Look & Omit<LinkProps, "className" | "children">;

/** 버튼 모양의 화면 이동 */
export function ButtonLink({ variant, size, icon, iconEnd, kbd, className, children, ...rest }: ButtonLinkProps) {
  return (
    <Link className={classes({ variant, size, className })} {...rest}>
      <Content icon={icon} iconEnd={iconEnd} kbd={kbd} size={size}>
        {children}
      </Content>
    </Link>
  );
}

type ButtonAnchorProps = Look & Omit<AnchorHTMLAttributes<HTMLAnchorElement>, "className" | "children">;

/** 버튼 모양의 SPA 밖 이동(M5: Google 로그인). 화면 안 이동은 ButtonLink를 쓴다 */
export function ButtonAnchor({ variant, size, icon, iconEnd, kbd, className, children, ...rest }: ButtonAnchorProps) {
  return (
    <a className={classes({ variant, size, className })} {...rest}>
      <Content icon={icon} iconEnd={iconEnd} kbd={kbd} size={size}>
        {children}
      </Content>
    </a>
  );
}
