/**
 * A titled box used to organise the athlete page.
 *
 * Props:
 *  - title:    the heading shown at the top of the box
 *  - children: whatever is written BETWEEN the opening and closing tags
 *
 * "children" is a special React prop. When you write:
 *
 *     <Section title="Activities">
 *       <p>Hello</p>
 *     </Section>
 *
 * React passes `<p>Hello</p>` to Section as `children`, and we decide
 * where to display it. This makes Section a flexible "container" component.
 */
export default function Section({ title, children }) {
  return (
    // In React, `style` takes a JavaScript object (hence the double braces:
    // the outer pair means "JavaScript here", the inner pair is the object).
    // CSS property names are written in camelCase: border-radius -> borderRadius.
    <section
      style={{
        border: "1px solid #ccc",
        borderRadius: 8,
        padding: 16,
        marginBottom: 20,
      }}
    >
      <h2 style={{ marginTop: 0 }}>{title}</h2>
      {children}
    </section>
  );
}
