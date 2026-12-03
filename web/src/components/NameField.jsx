export default function NameField({ name, onChange }) {
  return (
    <label className="name-field">
      Your name
      <input
        type="text"
        maxLength={20}
        value={name}
        placeholder="You"
        onChange={(e) => onChange(e.target.value)}
      />
    </label>
  )
}
