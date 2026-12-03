import Icon from './Icon'

export default function EmptyState({icon='inbox',title,children,className=''}){
 return <div className={'td-empty-state '+className.trim()} role="status">
  <span className="td-empty-state-icon" aria-hidden="true"><Icon name={icon} size={22}/></span>
  <div className="td-empty-state-copy"><strong>{title}</strong>{children&&<p>{children}</p>}</div>
 </div>
}
