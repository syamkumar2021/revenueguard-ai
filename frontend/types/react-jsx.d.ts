declare module "react" {
  export = React;
  export as namespace React;
  namespace React {
    type Key = string | number;
    type ReactNode = any;
    interface FormEvent<T = Element> {
      preventDefault(): void;
      target: T;
    }
    interface ChangeEvent<T = Element> {
      target: T & { value: string };
    }
    function useState<T>(initial: T): [T, (value: T | ((prev: T) => T)) => void];
    function useEffect(effect: () => void | (() => void), deps?: any[]): void;
  }
}

declare module "react/jsx-runtime" {
  export const jsx: any;
  export const jsxs: any;
  export const Fragment: any;
}

declare module "react/jsx-dev-runtime" {
  export const jsx: any;
  export const jsxs: any;
  export const Fragment: any;
}

declare namespace JSX {
  interface Element {}
  interface ElementClass {}
  interface IntrinsicElements {
    [elemName: string]: any;
  }
}