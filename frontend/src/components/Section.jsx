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
    // The look of the box (border, padding, background) is in index.css,
    // under the class "section".
    <section className="section">
      <h2>{title}</h2>
      {children}
    </section>
  );
}
